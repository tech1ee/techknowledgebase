package graphintro
import java.math.BigInteger

fun main(){
    val names=mutableListOf<String>()
    fun named(name:String,body:()->Unit){body();names.add(name)}
    fun refuses(body:()->Unit){var caught=false;try{body()}catch(_:IllegalArgumentException){caught=true};check(caught)}
    fun topoValid(n:Int,edges:List<Edge>,order:List<Int>?):Boolean=order!=null&&order.size==n&&order.toSet().size==n&&edges.all{order.indexOf(it.from)<order.indexOf(it.to)}
    named("empty graph and isolated vertex registry"){
        check(Graph(0).components().first==0);check(Graph(0,directed=true).topological()==emptyList<Int>())
        check(Graph(4,listOf(Edge(0,1))).components().first==3)
    }
    named("invalid endpoints counts and self query checked"){
        refuses{Graph(-1)};refuses{Graph(2,listOf(Edge(0,2)))};refuses{Graph(2).shortestPath(3,3)};refuses{Graph(0).bfs(0)}
    }
    named("directed graph never gains reverse edge"){
        val g=Graph(2,listOf(Edge(0,1)),true);check(g.bfs(1).order==listOf(1));check(g.shortestPath(1,0)==null)
    }
    named("copied edge input and defensive neighbors"){
        val edges=mutableListOf(Edge(0,1));val g=Graph(3,edges);edges.clear();check(g.neighbors(0).size==1)
        val copy=g.neighbors(0).toMutableList();copy.clear();check(g.neighbors(0).size==1)
    }
    named("self loops count twice and form undirected cycle"){
        val g=Graph(1,listOf(Edge(0,0)));check(g.neighbors(0).size==2&&g.undirectedCycle());check(g.bfs(0).order==listOf(0))
    }
    named("parallel parent edges preserve distinct identities"){
        check(Graph(2,listOf(Edge(0,1),Edge(0,1))).undirectedCycle());check(!Graph(2,listOf(Edge(0,1))).undirectedCycle())
    }
    named("BFS diamond first discovery parent and distance"){
        val g=Graph(5,listOf(Edge(0,1),Edge(0,2),Edge(1,3),Edge(2,3)),true)
        check(g.bfs(0).distance.contentEquals(intArrayOf(0,1,1,2,-1)));check(g.shortestPath(0,3)==listOf(0,1,3));check(g.shortestPath(0,4)==null)
    }
    named("all64 undirected graphs component cycle forest reference"){
        val pairs=(0..3).flatMap{u->(u+1..3).map{v->Edge(u,v)}}
        for(mask in 0 until 64){
            val edges=pairs.filterIndexed{i,_->mask and(1 shl i)!=0};val g=Graph(4,edges);val(count,label)=g.components()
            check(g.undirectedCycle()==(edges.size>4-count))
            for(u in 0..3)for(v in 0..3)check((label[u]==label[v])==(g.bfs(u).distance[v]>=0))
        }
    }
    named("frame DFS exact recursive preorder and postorder"){
        for(mask in 0 until 512){
            val edges=(0..2).flatMap{u->(0..2).map{v->Edge(u,v)}}.filterIndexed{i,_->mask and(1 shl i)!=0}
            val g=Graph(3,edges,true);val pre=mutableListOf<Int>();val post=mutableListOf<Int>();val seen=BooleanArray(3)
            fun visit(u:Int){seen[u]=true;pre.add(u);for(a in g.neighbors(u))if(!seen[a.to])visit(a.to);post.add(u)}
            visit(0);check(g.dfs(0)==Pair(pre,post))
        }
    }
    named("deep50000 frame traversal and topological completion"){
        val g=Graph(50000,(0 until 49999).map{Edge(it,it+1)},true)
        val(pre,post)=g.dfs(0);check(pre.size==50000&&post==pre.reversed());check(g.dfsTopological()==pre)
    }
    named("all512 digraph topological permutation oracle"){
        val permutations=listOf(listOf(0,1,2),listOf(0,2,1),listOf(1,0,2),listOf(1,2,0),listOf(2,0,1),listOf(2,1,0))
        for(mask in 0 until 512){
            val edges=(0..2).flatMap{u->(0..2).map{v->Edge(u,v)}}.filterIndexed{i,_->mask and(1 shl i)!=0}
            val g=Graph(3,edges,true);val possible=permutations.any{topoValid(3,edges,it)}
            for(order in listOf(g.topological(),g.dfsTopological())){check((order!=null)==possible);if(possible)check(topoValid(3,edges,order))}
        }
    }
    named("finished cross edge is not a directed cycle"){
        val edges=listOf(Edge(0,1),Edge(0,2),Edge(1,2));check(topoValid(3,edges,Graph(3,edges,true).dfsTopological()))
    }
    named("parallel indegrees and blocked cycle descendants"){
        check(Graph(3,listOf(Edge(0,1),Edge(0,1),Edge(1,2)),true).topological()==listOf(0,1,2))
        check(Graph(4,listOf(Edge(0,1),Edge(1,0),Edge(1,2)),true).topological()==null)
    }
    named("wrong direction algorithm contracts rejected"){
        refuses{Graph(2).topological()};refuses{Graph(2).dfsTopological()};refuses{Graph(2,directed=true).components()};refuses{Graph(2,directed=true).undirectedCycle()}
    }
    named("Dijkstra exact path exceeds signed Long"){
        val huge=BigInteger.ONE.shiftLeft(100);check(Graph(3,listOf(Edge(0,1,huge),Edge(1,2,huge)),true).dijkstra(0)==listOf(BigInteger.ZERO,huge,huge*BigInteger.TWO))
    }
    named("zero cycles stale heap entries and unreachable sentinel"){
        val e=listOf(Edge(0,1,BigInteger.TEN),Edge(0,2,BigInteger.ZERO),Edge(2,1,BigInteger.ONE),Edge(1,2,BigInteger.ZERO))
        check(Graph(4,e,true).dijkstra(0)==listOf(BigInteger.ZERO,BigInteger.ONE,BigInteger.ZERO,null))
    }
    named("negative even unreachable edge rejected"){
        refuses{Graph(3,listOf(Edge(1,2,BigInteger.valueOf(-1))),true).dijkstra(0)}
    }
    named("all729 nonnegative weighted digraphs Floyd reference"){
        val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{v->u to v}}
        for(code in 0 until 729){var x=code;val edges=mutableListOf<Edge>();for((u,v)in pairs){val digit=x%3;x/=3;if(digit>0)edges.add(Edge(u,v,BigInteger.valueOf((digit-1).toLong())))}
            val g=Graph(3,edges,true);val d=Array(3){arrayOfNulls<BigInteger>(3)};for(i in 0..2)d[i][i]=BigInteger.ZERO
            for(e in edges)d[e.from][e.to]=e.weight
            for(k in 0..2)for(i in 0..2)for(j in 0..2){val a=d[i][k];val b=d[k][j];if(a!=null&&b!=null){val candidate=a+b;val old=d[i][j];if(old==null||candidate<old)d[i][j]=candidate}}
            for(i in 0..2)check(g.dijkstra(i)==d[i].toList())
        }
    }
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
