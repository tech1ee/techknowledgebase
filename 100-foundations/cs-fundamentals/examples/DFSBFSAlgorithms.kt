package dfbpatterns

import binarytrees.Node
import graphintro.Edge
import graphintro.Graph
import java.math.BigInteger
import java.util.IdentityHashMap

/** Traversals require a finite proper binary tree; validation is a separate boundary cost. */
data class Orders(val preorder: List<Int>,val inorder: List<Int>,val postorder: List<Int>)
fun requireTree(root: Node?): Int {
    val seen=IdentityHashMap<Node,Boolean>();val stack=ArrayDeque<Node>()
    root?.let { stack.addLast(it) }
    while(stack.isNotEmpty()) {
        val node=stack.removeLast()
        require(!seen.containsKey(node)) { "cycle or shared child: not a proper tree" }
        seen[node]=true;node.left?.let { stack.addLast(it) };node.right?.let { stack.addLast(it) }
    }
    return seen.size
}
fun recursiveOrders(root: Node?): Orders {
    val pre=mutableListOf<Int>();val inside=mutableListOf<Int>();val post=mutableListOf<Int>()
    fun visit(node: Node?) {
        if(node==null)return
        pre.add(node.value);visit(node.left);inside.add(node.value);visit(node.right);post.add(node.value)
    }
    visit(root);return Orders(pre,inside,post)
}
fun preorderIterative(root: Node?): List<Int> {
    val result=mutableListOf<Int>();val stack=ArrayDeque<Node>();root?.let { stack.addLast(it) }
    while(stack.isNotEmpty()) {
        val node=stack.removeLast();result.add(node.value)
        node.right?.let { stack.addLast(it) };node.left?.let { stack.addLast(it) }
    }
    return result
}
fun levelOrder(root: Node?)=binarytrees.levels(root)
fun hasPathSum(root: Node?,target: BigInteger): Boolean {
    val stack=ArrayDeque<Pair<Node,BigInteger>>()
    root?.let { stack.addLast(it to BigInteger.valueOf(it.value.toLong())) }
    while(stack.isNotEmpty()) {
        val(node,total)=stack.removeLast()
        if(node.left==null && node.right==null && total==target)return true
        for(child in listOfNotNull(node.right,node.left))stack.addLast(child to total+BigInteger.valueOf(child.value.toLong()))
    }
    return false
}
fun numberIslands(rows: List<String>)=graphalg.islands(rows.map { it.toCharArray() }.toTypedArray())
fun wordExists(rows: List<String>,word: String)=backtrackstudy.wordExists(rows,word)
fun courseOrder(n: Int,prerequisites: List<Pair<Int,Int>>): List<Int>? =
    Graph(n,prerequisites.map { (course,prerequisite) -> Edge(prerequisite,course) },true).dfsTopological()
fun canFinish(n: Int,prerequisites: List<Pair<Int,Int>>)=courseOrder(n,prerequisites)!=null

data class Cell(val row: Int,val column: Int)
private val orthogonal=listOf(Cell(1,0),Cell(-1,0),Cell(0,1),Cell(0,-1))
private val eight=(-1..1).flatMap { r -> (-1..1).map { c -> Cell(r,c) } }.filter { it.row!=0 || it.column!=0 }
private fun width(grid: List<List<Int>>,allowed: Set<Int>): Int {
    val columns=grid.firstOrNull()?.size ?: 0
    require(grid.all { row -> row.size==columns && row.all { it in allowed } })
    return columns
}
private fun adjacent(cell: Cell,height: Int,width: Int,moves: List<Cell>): List<Cell> =
    moves.map { Cell(cell.row+it.row,cell.column+it.column) }.filter { it.row in 0 until height && it.column in 0 until width }
data class GridRoute(val cells: List<Cell>) {
    val edgeDistance: Int get()=cells.size-1
}
fun shortestBinaryPath(grid: List<List<Int>>): GridRoute? {
    val columns=width(grid,setOf(0,1))
    if(grid.isEmpty() || columns==0 || grid[0][0]!=0 || grid.last().last()!=0)return null
    val source=Cell(0,0);val target=Cell(grid.lastIndex,columns-1)
    val parent=mutableMapOf<Cell,Cell?>(source to null);val queue=ArrayDeque<Cell>();queue.addLast(source)
    while(queue.isNotEmpty()) {
        val cell=queue.removeFirst()
        if(cell==target) {
            val path=mutableListOf<Cell>();var cursor: Cell?=cell
            while(cursor!=null) { path.add(cursor);cursor=parent[cursor] }
            path.reverse();return GridRoute(path)
        }
        for(next in adjacent(cell,grid.size,columns,eight))if(grid[next.row][next.column]==0 && !parent.containsKey(next)) {
            parent[next]=cell;queue.addLast(next)
        }
    }
    return null
}
fun orangesRotting(grid: List<List<Int>>): Long {
    val columns=width(grid,setOf(0,1,2));val fresh=mutableSetOf<Cell>();val queue=ArrayDeque<Pair<Cell,Long>>()
    for(r in grid.indices)for(c in 0 until columns)when(grid[r][c]) {
        1 -> fresh.add(Cell(r,c))
        2 -> queue.addLast(Cell(r,c) to 0L)
    }
    var elapsed=0L
    while(queue.isNotEmpty()) {
        val(cell,time)=queue.removeFirst();elapsed=time
        for(next in adjacent(cell,grid.size,columns,orthogonal))if(fresh.remove(next))queue.addLast(next to time+1L)
    }
    return if(fresh.isEmpty())elapsed else -1L
}
fun wallsAndGates(grid: List<List<Int?>>): List<List<Long?>> {
    val columns=grid.firstOrNull()?.size ?: 0
    require(grid.all { row -> row.size==columns && row.all { it==null || it==0 || it== -1 } })
    val distance=grid.map { row -> row.map { if(it== -1)-1L else null }.toMutableList() }
    val queue=ArrayDeque<Cell>()
    for(r in grid.indices)for(c in 0 until columns)if(grid[r][c]==0) { distance[r][c]=0L;queue.addLast(Cell(r,c)) }
    while(queue.isNotEmpty()) {
        val cell=queue.removeFirst()
        for(next in adjacent(cell,grid.size,columns,orthogonal))if(distance[next.row][next.column]==null) {
            distance[next.row][next.column]=checkNotNull(distance[cell.row][cell.column])+1L;queue.addLast(next)
        }
    }
    return distance.map { it.toList() }
}
fun wordLadder(begin: String,end: String,words: List<String>): List<String>? {
    require(begin.isNotEmpty() && begin.length==end.length)
    fun valid(word: String)=word.length==begin.length && word.all { it in 'a'..'z' }
    require(valid(begin) && valid(end) && words.all(::valid))
    if(begin==end)return listOf(begin)
    val unseen=words.toMutableSet()
    if(end !in unseen)return null
    unseen.remove(begin)
    val parent=mutableMapOf<String,String?>(begin to null);val queue=ArrayDeque<String>();queue.addLast(begin)
    while(queue.isNotEmpty()) {
        val word=queue.removeFirst()
        if(word==end) {
            val result=mutableListOf<String>();var cursor: String?=word
            while(cursor!=null) { result.add(cursor);cursor=parent[cursor] }
            result.reverse();return result
        }
        val chars=word.toCharArray()
        for(index in chars.indices) {
            val original=chars[index]
            for(letter in 'a'..'z')if(letter!=original) {
                chars[index]=letter;val candidate=String(chars)
                if(unseen.remove(candidate)) { parent[candidate]=word;queue.addLast(candidate) }
            }
            chars[index]=original
        }
    }
    return null
}
fun ladderLength(begin: String,end: String,words: List<String>)=wordLadder(begin,end,words)?.size ?: 0
class Link(var value: Int) { val neighbors=mutableListOf<Link?>() }
fun cloneGraph(root: Link?): Link? {
    if(root==null)return null
    val copies=IdentityHashMap<Link,Link>();copies[root]=Link(root.value)
    val queue=ArrayDeque<Link>();queue.addLast(root)
    while(queue.isNotEmpty()) {
        val original=queue.removeFirst();val copy=checkNotNull(copies[original])
        for(neighbor in original.neighbors) {
            if(neighbor==null) { copy.neighbors.add(null);continue }
            if(!copies.containsKey(neighbor)) { copies[neighbor]=Link(neighbor.value);queue.addLast(neighbor) }
            copy.neighbors.add(checkNotNull(copies[neighbor]))
        }
    }
    return copies[root]
}
