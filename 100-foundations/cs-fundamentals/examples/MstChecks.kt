package mststudy
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger

private fun edge(u:Int,v:Int,w:Long)=Edge(u,v,BigInteger.valueOf(w))
private fun partitions(n:Int,all:List<Edge>):Pair<List<Int>,Int>{
 val rows=Array(n){mutableListOf<Int>()};for(e in all){rows[e.from].add(e.to);rows[e.to].add(e.from)}
 val labels=IntArray(n){-1};var count=0
 for(start in 0 until n)if(labels[start]==-1){labels[start]=count;val stack=ArrayDeque<Int>();stack.addLast(start);while(stack.isNotEmpty())for(v in rows[stack.removeLast()])if(labels[v]==-1){labels[v]=count;stack.addLast(v)};count++}
 return labels.toList() to count
}
private fun forests(n:Int,all:List<Edge>):List<Pair<BigInteger,Set<Int>>>{
 val(target,count)=partitions(n,all);val result=mutableListOf<Pair<BigInteger,Set<Int>>>()
 for(mask in 0 until(1 shl all.size))if(Integer.bitCount(mask)==n-count){val ids=all.indices.filter{mask and(1 shl it)!=0};val labels=partitions(n,ids.map{all[it]}).first
  if((0 until n).all{u->(0 until n).all{v->(labels[u]==labels[v])==(target[u]==target[v])}})result.add(ids.fold(BigInteger.ZERO){s,i->s+all[i].weight}to ids.toSet())
 }
 return result
}
fun main(){
 val names=mutableListOf<String>()
 fun named(name:String,body:()->Unit){body();names.add(name)}
 fun refuses(body:()->Unit){var caught=false;try{body()}catch(_:IllegalArgumentException){caught=true};check(caught)}
 fun family(body:(Graph,List<Edge>)->Unit){val pairs=(0..3).flatMap{u->(u+1..3).map{v->u to v}}
  for(code in 0 until 4096){var x=code;val all=mutableListOf<Edge>();for((u,v)in pairs){val digit=x%4;x/=4;if(digit!=0)all.add(edge(u,v,when(digit){1->-1;2->0;else->2}))};body(Graph(4,all),all)}
 }
 fun witness(g:Graph,all:List<Edge>,r:Forest,ref:List<Pair<BigInteger,Set<Int>>>){check(r.vertices==g.size&&r.edgeIds.size==g.size-r.components&&r.edgeIds.toSet().size==r.edgeIds.size);check(r.weight==ref.minOf{it.first});check(r.weight to r.edgeIds.toSet()in ref);check(r.weight==r.edgeIds.fold(BigInteger.ZERO){s,i->s+all[i].weight})}
 named("empty singleton isolated forest and tree policies"){
  for(fn in listOf(::kruskal,::primLazy,::primDense,::boruvka)){check(fn(Graph(0))==Forest(0,BigInteger.ZERO,emptyList(),0));check(fn(Graph(1)).isTree);val r=fn(Graph(5,listOf(edge(1,2,3),edge(3,4,-1))));check(r.weight==BigInteger.TWO&&r.components==3)}
  check(minimumTree(Graph(0))==null&&minimumTree(Graph(3,listOf(Edge(1,2))))==null)
 }
 named("all4096 Kruskal forest subset oracle"){family{g,all->witness(g,all,kruskal(g),forests(4,all))}}
 named("all4096 lazy Prim forest subset oracle"){family{g,all->witness(g,all,primLazy(g),forests(4,all))}}
 named("all4096 dense Prim forest subset oracle"){family{g,all->witness(g,all,primDense(g),forests(4,all))}}
 named("all4096 Boruvka forest subset oracle"){family{g,all->witness(g,all,boruvka(g),forests(4,all))}}
 named("all4096 alternative strict costs and exact exchange witnesses"){family{g,all->val base=kruskal(g);if(base.isTree){val ref=forests(4,all);val r=alternatives(g)
  check(r.different?.weight==ref.filter{it.second!=base.edgeIds.toSet()}.minOfOrNull{it.first});check(r.strict?.weight==ref.filter{it.first>base.weight}.minOfOrNull{it.first})
  for(value in listOfNotNull(r.different,r.strict)){val ids=base.edgeIds.toMutableSet();check(ids.remove(value.removeId));check(ids.add(value.addId));check(value.weight to ids in ref)}
 }}}
 named("negative loops ignored parallel identities retained"){
  val g=Graph(2,listOf(edge(0,0,-999),edge(0,1,5),edge(0,1,2),edge(1,0,2)))
  for(fn in listOf(::kruskal,::primLazy,::primDense,::boruvka))check(fn(g).edgeIds==listOf(2))
  val r=alternatives(g);check(r.different?.weight==BigInteger.TWO&&r.strict?.weight==BigInteger.valueOf(5))
 }
 named("negative and beyondLong exact sums and differences"){
  val negative=Graph(3,listOf(edge(0,1,-8),edge(1,2,-4),edge(0,2,-2)));check(alternatives(negative).strict?.weight==BigInteger.valueOf(-10))
  val h=BigInteger.ONE.shiftLeft(100);val g=Graph(3,listOf(Edge(0,1,h),Edge(1,2,h),Edge(0,2,h+BigInteger.ONE)))
  for(fn in listOf(::kruskal,::primLazy,::primDense,::boruvka))check(fn(g).weight==h*BigInteger.TWO)
  check(alternatives(g).strict?.weight==h*BigInteger.TWO+BigInteger.ONE)
 }
 named("equal optimum versus strict alternative uses distinct top two"){
  val g=Graph(3,listOf(edge(0,1,1),edge(1,2,2),edge(0,2,2)));val r=alternatives(g)
  check(r.different?.weight==BigInteger.valueOf(3)&&r.strict?.weight==BigInteger.valueOf(4));check(PathTopTwo(g,r.tree).query(0,2).map{it.weight}==listOf(BigInteger.TWO,BigInteger.ONE))
  val tied=alternatives(Graph(3,listOf(Edge(0,1),Edge(1,2),Edge(0,2))));check(tied.different?.weight==BigInteger.TWO&&tied.strict==null)
 }
 named("equal weights do not imply nonunique tree"){
  val r=alternatives(Graph(3,listOf(Edge(0,1),Edge(1,2))));check(r.different==null&&r.strict==null)
 }
 named("direction connectivity and binary-index domain guards"){
  for(fn in listOf(::kruskal,::primLazy,::primDense,::boruvka))refuses{fn(Graph(2,directed=true))}
  refuses{alternatives(Graph(0))};refuses{alternatives(Graph(3,listOf(Edge(0,1))))}
  val g=Graph(3,listOf(Edge(0,1),Edge(1,2)));refuses{PathTopTwo(g,Forest(3,BigInteger.TWO,listOf(0,0),1))};refuses{PathTopTwo(g,kruskal(g)).query(0,3)}
 }
 named("DSU union histories against independent connectivity"){
  val pairs=(0..3).flatMap{u->(u+1..3).map{v->u to v}}
  for(a in pairs)for(b in pairs)for(c in pairs){val d=DisjointSet(4);val seen=mutableListOf<Edge>();for((u,v)in listOf(a,b,c)){val labels=partitions(4,seen).first;check(d.union(u,v)==(labels[u]!=labels[v]));seen.add(Edge(u,v));val(now,count)=partitions(4,seen);check(d.components==count);for(x in 0..3)for(y in 0..3)check((d.find(x)==d.find(y))==(now[x]==now[y]))}}
 }
 named("DSU iterative30000 sequence and invalid inputs"){
  val d=DisjointSet(30000);for(v in 1 until 30000)d.union(v-1,v);check(d.components==1&&d.find(0)==d.find(29999));check(!d.union(0,29999));refuses{d.find(-1)};refuses{DisjointSet(-1)}
 }
 named("binary lifting negative path and empty maximum"){
  val g=Graph(3,listOf(edge(0,1,-9),edge(1,2,-4)));val q=PathTopTwo(g,kruskal(g));check(q.query(1,1).isEmpty());check(q.query(0,2).map{it.weight}==listOf(BigInteger.valueOf(-4),BigInteger.valueOf(-9)))
 }
 named("binary lifting explicit path reference on branched tree"){
  val all=(1..9).map{edge(it,(it-1)/2,(it%5-4).toLong())};val g=Graph(10,all);val q=PathTopTwo(g,kruskal(g));val rows=Array(10){mutableListOf<Pair<Int,BigInteger>>()};for(e in all){rows[e.from].add(e.to to e.weight);rows[e.to].add(e.from to e.weight)}
  for(s in 0..9)for(t in 0..9){data class Pending(val u:Int,val parent:Int,val path:List<BigInteger>);val stack=ArrayDeque<Pending>();stack.addLast(Pending(s,-1,emptyList()));var expected=emptyList<BigInteger>()
   while(stack.isNotEmpty()){val item=stack.removeLast();if(item.u==t){expected=item.path.distinct().sortedDescending().take(2);break};for((v,w)in rows[item.u])if(v!=item.parent)stack.addLast(Pending(v,item.u,item.path+w))}
   check(q.query(s,t).map{it.weight}==expected)
  }
 }
 named("dynamic levels deep10000 tree without recursion"){
  val g=Graph(10000,(1 until 10000).map{edge(it-1,it,-it.toLong())});val q=PathTopTwo(g,kruskal(g));check(q.levels==14);check(q.query(0,9999).map{it.weight}==listOf(BigInteger.valueOf(-1),BigInteger.valueOf(-2)))
 }
 named("lazy internal edges and tied Boruvka candidates filtered"){
  val g=Graph(4,listOf(edge(0,1,1),edge(0,2,4),edge(1,2,2),edge(2,3,3),edge(0,3,9)));check(primLazy(g).weight==BigInteger.valueOf(6));check(boruvka(Graph(3,listOf(Edge(0,1),Edge(1,2),Edge(2,0)))).edgeIds.size==2)
 }
 named("snapshot repeated queries preserve source graph"){
  val reordered=Graph(3,listOf(edge(2,0,1),edge(1,2,2),edge(0,1,9)));for(fn in listOf(::kruskal,::primLazy,::primDense,::boruvka))check(fn(reordered).edgeIds.toSet()==setOf(0,1))
  val input=mutableListOf(edge(0,1,2),edge(1,2,3));val g=Graph(3,input);input.clear();check(kruskal(g).weight==BigInteger.valueOf(5));check(kruskal(g)==kruskal(g));check(alternatives(Graph(1,listOf(edge(0,0,-1)))).different==null)
 }
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
