package flowstudy
import java.math.BigInteger
import kotlin.random.Random
private fun e(u:Int,v:Int,c:Long)=Edge(u,v,BigInteger.valueOf(c))
private fun cutMinimum(g:FlowNetwork,s:Int,t:Int):BigInteger=(0 until(1 shl g.size)).filter{it and(1 shl s)!=0&&it and(1 shl t)==0}.minOf{mask->g.edges.filter{mask and(1 shl it.from)!=0&&mask and(1 shl it.to)==0}.fold(BigInteger.ZERO){sum,edge->sum+edge.capacity}}
fun main(){
 val names=mutableListOf<String>();val algorithms=listOf("dfs","edmonds_karp","dinic")
 fun named(name:String,body:()->Unit){body();names.add(name)}
 fun refuses(body:()->Unit){var caught=false;try{body()}catch(_:IllegalArgumentException){caught=true};check(caught)}
 fun checked(g:FlowNetwork,s:Int,t:Int,a:String):FlowResult{val r=g.solve(s,t,a);check(verify(g,s,t,r));check(r.value==cutMinimum(g,s,t));return r}
 fun family(body:(FlowNetwork)->Unit){val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{v->u to v}}
  for(code in 0 until 4096){var x=code;val edges=mutableListOf<Edge>();for((u,v)in pairs){val digit=x%4;x/=4;if(digit>0)edges.add(e(u,v,(digit-1).toLong()))};body(FlowNetwork(3,edges))}
 }
 named("all4096 Edmonds-Karp independent cut and feasible-flow oracle"){family{checked(it,0,2,"edmonds_karp")}}
 named("all4096 Dinic independent cut and feasible-flow oracle"){family{checked(it,0,2,"dinic")}}
 named("all4096 DFS augmentation independent cut oracle"){family{checked(it,0,2,"dfs")}}
 named("all64 graphs every ordered terminal pair and algorithm"){
  val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{v->u to v}}
  for(mask in 0 until 64){val g=FlowNetwork(3,pairs.filterIndexed{i,_->mask and(1 shl i)!=0}.map{e(it.first,it.second,1)})
   for(s in 0..2)for(t in 0..2)if(s!=t)for(a in algorithms)checked(g,s,t,a)
  }
 }
 named("actual reverse cancellation and saturated sink13 bound"){
  val g=FlowNetwork(4,listOf(e(0,1,1),e(1,2,1),e(2,3,1),e(0,2,1),e(1,3,1)));val r=checked(g,0,3,"dfs")
  check(r.cancellationArcs.signum()>0&&r.flows==listOf(1L,0L,1L,1L,1L).map{BigInteger.valueOf(it)})
  val bound=FlowNetwork(4,listOf(e(0,1,10),e(0,2,10),e(1,3,5),e(2,3,8),e(1,2,2),e(2,1,5)));for(a in algorithms)check(checked(bound,0,3,a).value==BigInteger.valueOf(13))
 }
 named("parallel antiparallel self and zero arcs keep identity"){
  for(a in algorithms){check(checked(FlowNetwork(2,listOf(e(0,1,3),e(0,1,4))),0,1,a).flows==listOf(BigInteger.valueOf(3),BigInteger.valueOf(4)))
   val anti=FlowNetwork(3,listOf(e(0,1,3),e(1,0,7),e(1,2,3),e(2,1,5)));check(checked(anti,0,2,a).flows==listOf(3L,0L,3L,0L).map{BigInteger.valueOf(it)})
   val loops=FlowNetwork(3,listOf(e(0,0,99),e(0,1,0),e(0,1,2),e(1,1,7),e(1,2,2),e(2,2,9)));check(checked(loops,0,2,a).flows==listOf(0L,0L,2L,0L,2L,0L).map{BigInteger.valueOf(it)})
  }
 }
 named("network size capacities equal terminals and algorithm guards"){
  refuses{FlowNetwork(-1)};refuses{FlowNetwork(2,listOf(e(0,1,-1)))};refuses{FlowNetwork(2,listOf(e(0,2,1)))}
  refuses{FlowNetwork(2).solve(0,0)};refuses{FlowNetwork(0).solve(0,0)};refuses{FlowNetwork(2).solve(0,2)};refuses{FlowNetwork(2).solve(0,1,"bad")}
 }
 named("exact beyondLong values and augmentation count separate"){
  val h=BigInteger.ONE.shiftLeft(100);val g=FlowNetwork(4,listOf(Edge(0,1,h),Edge(0,2,h),Edge(1,3,h),Edge(2,3,h)))
  for(a in algorithms)check(checked(g,0,3,a).value==h*BigInteger.TWO)
  val r=FlowNetwork(2,listOf(Edge(0,1,h))).solve(0,1,"dfs");check(r.augmentations==BigInteger.ONE&&r.value==h)
 }
 named("snapshot repeated and reverse terminal queries are fresh"){
  val edges=mutableListOf(e(0,1,5));val g=FlowNetwork(2,edges);edges.clear();var frozen=false;try{(g.edges as MutableList<Edge>).clear()}catch(_:UnsupportedOperationException){frozen=true};check(frozen);check(g.solve(0,1)==g.solve(0,1));check(g.solve(1,0).value==BigInteger.ZERO)
 }
 named("cut witness uses only original arcs including zero capacity"){
  val g=FlowNetwork(3,listOf(e(0,1,2),e(2,1,7),e(0,2,0)));val r=checked(g,0,2,"dinic");check(r.cutEdges==listOf(2));check(checked(FlowNetwork(2),0,1,"dinic").value==BigInteger.ZERO)
 }
 named("certificate rejects invalid capacity conservation side or cut"){
  val g=FlowNetwork(3,listOf(e(0,1,3),e(1,2,3)));val r=g.solve(0,2)
  refuses{verify(g,0,2,r.copy(flows=listOf(BigInteger.valueOf(4),BigInteger.valueOf(4))))}
  refuses{verify(g,0,2,r.copy(flows=listOf(BigInteger.valueOf(3),BigInteger.TWO)))}
  refuses{verify(g,0,2,r.copy(cutEdges=emptyList()))};refuses{verify(g,0,2,r.copy(sourceSide=setOf(0,2)))}
  val loop=FlowNetwork(3,listOf(e(0,1,2),e(1,2,2),e(1,1,5)));check(verify(loop,0,2,loop.solve(0,2).copy(flows=listOf(BigInteger.TWO,BigInteger.TWO,BigInteger.valueOf(3)))))
 }
 named("Dinic successful phase distances strictly increase"){
  val g=FlowNetwork(4,listOf(e(0,3,1),e(0,1,2),e(1,3,1),e(1,2,1),e(2,3,1)));val r=checked(g,0,3,"dinic");check(r.phaseLevels==listOf(1,2,3))
 }
 named("deep10000 all solvers use explicit paths"){
  val g=FlowNetwork(10000,(0 until 9999).map{e(it,it+1,1)})
  for(a in algorithms){val r=g.solve(0,9999,a);check(r.value==BigInteger.ONE&&verify(g,0,9999,r))}
 }
 named("seeded200 five-vertex multigraphs versus every cut"){
  val random=Random(47)
  repeat(200){val g=FlowNetwork(5,List(random.nextInt(14)){e(random.nextInt(5),random.nextInt(5),random.nextInt(5).toLong())});for(a in algorithms)checked(g,0,4,a)}
 }
 named("all512 bipartite matching and Konig cover oracle"){
  val pairs=(0..2).flatMap{u->(0..2).map{v->u to v}}
  for(mask in 0 until 512){val edges=pairs.filterIndexed{i,_->mask and(1 shl i)!=0};var optimum=0
   for(subset in 0 until(1 shl edges.size)){val chosen=edges.filterIndexed{i,_->subset and(1 shl i)!=0};if(chosen.map{it.first}.toSet().size==chosen.size&&chosen.map{it.second}.toSet().size==chosen.size)optimum=maxOf(optimum,chosen.size)}
   for(a in listOf("edmonds_karp","dinic")){val r=bipartiteMatching(3,3,edges,a);check(r.size==optimum&&r.leftCover.size+r.rightCover.size==optimum);check(edges.all{it.first in r.leftCover||it.second in r.rightCover});check(r.pairs.map{it.first}.toSet().size==r.size&&r.pairs.map{it.second}.toSet().size==r.size)}
  }
 }
 named("zero-based matching duplicate empty and invalid domains"){
  check(bipartiteMatching(2,2,listOf(0 to 0,0 to 0,0 to 1,1 to 0)).pairs.toSet()==setOf(0 to 1,1 to 0));check(bipartiteMatching(0,3,emptyList()).size==0)
  refuses{bipartiteMatching(-1,2,emptyList())};refuses{bipartiteMatching(2,2,listOf(2 to 0))};refuses{bipartiteMatching(Int.MAX_VALUE,1,emptyList())}
 }
 named("project closed subsets all27 profits and512 dependency graphs"){
  val pairs=(0..2).flatMap{u->(0..2).map{v->u to v}};val values=listOf(-2L,0L,3L)
  for(code in 0 until 27){var x=code;val profits=List(3){val p=BigInteger.valueOf(values[x%3]);x/=3;p}
   for(mask in 0 until 512){val dependencies=pairs.filterIndexed{i,_->mask and(1 shl i)!=0};val optimum=(0 until 8).filter{subset->dependencies.all{(u,v)->subset and(1 shl u)==0||subset and(1 shl v)!=0}}.maxOf{subset->(0..2).filter{subset and(1 shl it)!=0}.fold(BigInteger.ZERO){sum,v->sum+profits[v]}}
    val r=projectSelection(profits,dependencies);check(r.profit==optimum&&r.chosen.fold(BigInteger.ZERO){sum,v->sum+profits[v]}==optimum);check(dependencies.all{it.first !in r.chosen||it.second in r.chosen})
   }
  }
 }
 named("project dependency direction finite penalty huge cycles and invalid"){
  val r=projectSelection(listOf(10L,-7L,2L).map{BigInteger.valueOf(it)},listOf(0 to 1));check(r==Selection(BigInteger.valueOf(5),setOf(0,1,2),BigInteger.valueOf(7)))
  check(projectSelection(emptyList(),emptyList()).profit==BigInteger.ZERO);val h=BigInteger.ONE.shiftLeft(100);check(projectSelection(listOf(h,BigInteger.ONE.negate()),listOf(0 to 1,1 to 0,0 to 0)).profit==h-BigInteger.ONE)
  refuses{projectSelection(listOf(BigInteger.ONE),listOf(0 to 1))}
 }
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
