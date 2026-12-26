package persistents
import java.math.BigInteger

/** Caller supplies an immutable payload, pure associative combine and identity. */
class PersistentTree<T>(values: List<T>, private val identity: T, private val combine: (T,T)->T) {
    internal class Node<T>(val aggregate: T, val left: Node<T>? = null, val right: Node<T>? = null)
    private class Version<T>(var root: Node<T>?, var alive: Boolean = true)
    private val n = values.size
    private val roots = mutableListOf<Version<T>>()
    init {
        val source=values.toList()
        fun build(l:Int,r:Int):Node<T>? {
            if(l==r)return null
            if(r-l==1)return Node(source[l])
            val m=l+(r-l)/2;val a=build(l,m)!!;val b=build(m,r)!!
            return Node(combine(a.aggregate,b.aggregate),a,b)
        }
        roots.add(Version(build(0,n)))
    }
    internal fun root(version:Int):Node<T>? { require(version in roots.indices && roots[version].alive); return roots[version].root }
    fun versionsCreated():Int=roots.size
    fun release(version:Int) { root(version);roots[version].alive=false;roots[version].root=null }
    private fun point(index:Int) { require(index in 0 until n) }
    fun get(version:Int,index:Int):T {
        var node=root(version);point(index);var l=0;var r=n
        while(r-l>1){val m=l+(r-l)/2;if(index<m){node=node!!.left;r=m}else{node=node!!.right;l=m}}
        return node!!.aggregate
    }
    fun set(version:Int,index:Int,value:T):Int {
        val original=root(version);point(index)
        fun change(node:Node<T>,l:Int,r:Int):Node<T> {
            if(r-l==1)return Node(value)
            val m=l+(r-l)/2
            val a=if(index<m)change(node.left!!,l,m)else node.left!!
            val b=if(index>=m)change(node.right!!,m,r)else node.right!!
            return Node(combine(a.aggregate,b.aggregate),a,b)
        }
        val changed=change(original!!,0,n)
        roots.add(Version(changed));return roots.lastIndex
    }
    fun fold(version:Int,left:Int,right:Int):T {
        val original=root(version);require(left>=0 && left<=right && right<=n)
        if(left==right)return identity
        fun query(node:Node<T>,l:Int,r:Int):T {
            if(left>=r || right<=l)return identity
            if(left<=l && r<=right)return node.aggregate
            val m=l+(r-l)/2;return combine(query(node.left!!,l,m),query(node.right!!,m,r))
        }
        return query(original!!,0,n)
    }
    fun toList(version:Int):List<T> {
        val original=root(version)?:return emptyList();val result=mutableListOf<T>();val stack=ArrayDeque<Node<T>>();stack.addLast(original)
        while(stack.isNotEmpty()){val node=stack.removeLast();if(node.left==null)result.add(node.aggregate)else{stack.addLast(node.right!!);stack.addLast(node.left)}}
        return result
    }
}
class UndoArray<T>(values:List<T>) {
    private val tree=PersistentTree<T?>(values.toList(),null){a,b->a?:b}
    private val history=mutableListOf(0)
    private var cursor=0
    fun values():List<T?> = tree.toList(history[cursor])
    fun set(index:Int,value:T) {
        val version=tree.set(history[cursor],index,value)
        for(old in history.subList(cursor+1,history.size).toList())tree.release(old)
        history.subList(cursor+1,history.size).clear();history.add(version);cursor++
    }
    fun undo():Boolean { if(cursor==0)return false;cursor--;return true }
    fun redo():Boolean { if(cursor+1==history.size)return false;cursor++;return true }
}
class KthSmallest(values:IntArray) {
    private val n=values.size
    private val sorted=values.sorted().distinct()
    private val tree=PersistentTree(List(sorted.size){0},0,Int::plus)
    private val versions=mutableListOf(0)
    init { for(value in values){val i=sorted.binarySearch(value);val v=versions.last();versions.add(tree.set(v,i,tree.get(v,i)+1))} }
    fun query(left:Int,right:Int,rank:Int):Int {
        require(left>=0 && left<right && right<=n && rank in 1..right-left)
        var a=tree.root(versions[left])!!;var b=tree.root(versions[right])!!;var l=0;var r=sorted.size;var k=rank
        while(r-l>1){val m=l+(r-l)/2;val count=b.left!!.aggregate-a.left!!.aggregate
            if(k<=count){a=a.left;b=b.left;r=m}else{k-=count;a=a.right!!;b=b.right!!;l=m}}
        return sorted[l]
    }
}
class Persistent2DSum(matrix:Array<LongArray>) {
    private val n=matrix.size
    private val m=if(n==0)0 else matrix[0].size
    private val tree=PersistentTree(List(n){BigInteger.ZERO},BigInteger.ZERO){a,b->a+b}
    private val columns=mutableListOf(0)
    init { require(matrix.all{it.size==m});for(j in 0 until m){var version=columns.last();for(i in 0 until n)version=tree.set(version,i,tree.get(version,i)+BigInteger.valueOf(matrix[i][j]));columns.add(version)} }
    fun query(top:Int,left:Int,bottom:Int,right:Int):BigInteger {
        require(top>=0 && top<=bottom && bottom<=n && left>=0 && left<=right && right<=m)
        return tree.fold(columns[right],top,bottom)-tree.fold(columns[left],top,bottom)
    }
}
