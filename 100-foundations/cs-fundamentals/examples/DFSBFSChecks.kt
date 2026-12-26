package dfbpatterns
import binarytrees.Node
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger
fun main() {
    val names=mutableListOf<String>()
    fun verify(name: String,okay: Boolean) { check(okay) { name };names.add(name) }
    fun rejects(action: ()->Unit)=try { action();false }catch(_: IllegalArgumentException) { true }
    val tree=Node(1,Node(2,Node(4),Node(5)),Node(3,null,Node(6)))
    verify("three tree event orders",recursiveOrders(tree)==Orders(listOf(1,2,4,5,3,6),listOf(4,2,5,1,3,6),listOf(4,5,2,6,3,1)))
    verify("iterative preorder",preorderIterative(tree)==recursiveOrders(tree).preorder)
    verify("saved level boundary",levelOrder(tree)==listOf(listOf(1),listOf(2,3),listOf(4,5,6)))
    verify("empty traversals",recursiveOrders(null)==Orders(emptyList(),emptyList(),emptyList()) && levelOrder(null).isEmpty())
    val shared=Node(7)
    verify("proper tree identity validation",requireTree(Node(7,Node(7),Node(7)))==3 && rejects { requireTree(Node(1,shared,shared)) })
    val cycle=Node(0);cycle.left=cycle
    verify("tree cycle rejection",rejects { requireTree(cycle) })
    verify("path sum leaf and negatives",hasPathSum(Node(10,Node(-8)),BigInteger.valueOf(2)) && !hasPathSum(Node(5,Node(1)),BigInteger.valueOf(5)))
    verify("exact large path sum",hasPathSum(Node(Int.MAX_VALUE,Node(Int.MAX_VALUE)),BigInteger("4294967294")))
    var chain: Node?=null
    for(i in 4999 downTo 0)chain=Node(i,chain)
    verify("deep explicit tree stack",preorderIterative(chain)==(0..4999).toList())
    val graph=Graph(4,listOf(Edge(0,1),Edge(0,2),Edge(1,3),Edge(2,3),Edge(2,3)),true)
    verify("BFS enqueue discovery",graph.bfs(0).order==listOf(0,1,2,3) && graph.bfs(0).distance.toList()==listOf(0,1,1,2))
    verify("DFS frame finish events",graph.dfs(0)==(listOf(0,1,3,2) to listOf(3,1,2,0)))
    verify("whole graph components",Graph(6,listOf(Edge(0,1),Edge(2,3))).components().first==4)
    verify("parallel undirected cycle",Graph(2,listOf(Edge(0,1),Edge(0,1))).undirectedCycle())
    verify("directed gray versus black",canFinish(3,listOf(1 to 0,2 to 0,1 to 2)) && !canFinish(2,listOf(1 to 0,0 to 1)))
    verify("course direction and zero graph",courseOrder(2,listOf(1 to 0))==listOf(0,1) && courseOrder(0,emptyList())==emptyList<Int>())
    val(distance,owner)=graphalg.multiSource(Graph(5,listOf(Edge(0,1),Edge(1,2),Edge(2,3))),listOf(0,3,0))
    verify("nearest source initialization",distance.toList()==listOf(0,1,1,0,-1) && owner[1]==0 && owner[2]==3)
    verify("four neighbor island semantics",numberIslands(listOf("10","01"))==2)
    verify("island shape validation",rejects { numberIslands(listOf("10","1")) })
    val route=checkNotNull(shortestBinaryPath(listOf(listOf(0,1),listOf(1,0))))
    verify("eight neighbor route and units",route.cells==listOf(Cell(0,0),Cell(1,1)) && route.edgeDistance==1)
    verify("binary empty and singleton",shortestBinaryPath(emptyList())==null && shortestBinaryPath(listOf(listOf(0)))?.edgeDistance==0)
    verify("binary shape and alphabet",rejects { shortestBinaryPath(listOf(listOf(0),listOf(0,0))) } && rejects { shortestBinaryPath(listOf(listOf(2))) })
    verify("simultaneous orange propagation",orangesRotting(listOf(listOf(2,1,1),listOf(1,1,0),listOf(0,1,1)))==4L)
    verify("orange empty and impossible",orangesRotting(emptyList())==0L && orangesRotting(listOf(listOf(1)))== -1L)
    verify("gate distances walls and unreachable",wallsAndGates(listOf(listOf(0,null,-1),listOf(null,null,null)))==listOf(listOf(0L,1L,-1L),listOf(1L,2L,3L)) && wallsAndGates(listOf(listOf(null)))==listOf(listOf<Long?>(null)))
    verify("gate no finite infinity",rejects { wallsAndGates(listOf(listOf(Int.MAX_VALUE))) })
    verify("word ladder witness length",ladderLength("hit","cog",listOf("hit","hot","dot","dog","cog","hot"))==5)
    verify("word ladder identity and failure",wordLadder("a","a",emptyList())==listOf("a") && wordLadder("a","b",emptyList())==null)
    verify("word ladder alphabet contract",rejects { wordLadder("A","b",emptyList()) })
    verify("reused word path visitation",wordExists(listOf("😀#"),"😀#") && !wordExists(listOf("#AB"),"#A#"))
    val a=Link(7);val b=Link(7);val c=Link(7);a.neighbors.addAll(listOf(a,b,b,c,null));b.neighbors.add(a)
    val copy=checkNotNull(cloneGraph(a))
    verify("clone self shared equal values and null slots",copy!==a && copy.neighbors[0]===copy && copy.neighbors[1]===copy.neighbors[2] && copy.neighbors[1]!==copy.neighbors[3] && copy.neighbors[1]?.neighbors?.first()===copy && copy.neighbors[4]==null)
    b.value=99;a.neighbors.clear()
    verify("clone independent payload and adjacency",copy.neighbors[1]?.value==7 && copy.neighbors.size==5 && cloneGraph(null)==null)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
