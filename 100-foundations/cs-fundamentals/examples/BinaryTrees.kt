package binarytrees

/** Identity equality: distinct nodes can carry equal payloads. Proper finite trees only. */
class Node(var value:Int,var left:Node?=null,var right:Node?=null)

fun inorder(root:Node?):List<Int>{
    val result=mutableListOf<Int>();val stack=ArrayDeque<Node>();var current=root
    while(current!=null || stack.isNotEmpty()){
        while(current!=null){stack.addLast(current);current=current.left}
        val node=stack.removeLast();result.add(node.value);current=node.right
    }
    return result
}
fun preorder(node:Node?):List<Int>{
    val result=mutableListOf<Int>()
    fun visit(n:Node?){if(n==null)return;result.add(n.value);visit(n.left);visit(n.right)}
    visit(node);return result
}
fun postorder(node:Node?):List<Int>{
    val result=mutableListOf<Int>()
    fun visit(n:Node?){if(n==null)return;visit(n.left);visit(n.right);result.add(n.value)}
    visit(node);return result
}
fun levels(root:Node?):List<List<Int>>{
    if(root==null)return emptyList()
    val queue=ArrayDeque<Node>();queue.addLast(root);val result=mutableListOf<List<Int>>()
    while(queue.isNotEmpty()){
        val count=queue.size;val level=mutableListOf<Int>()
        repeat(count){val n=queue.removeFirst();level.add(n.value);n.left?.let{queue.addLast(it)};n.right?.let{queue.addLast(it)}}
        result.add(level)
    }
    return result
}
fun height(node:Node?):Int=if(node==null)-1 else 1+maxOf(height(node.left),height(node.right))
fun valid(node:Node?,lower:Int?=null,upper:Int?=null):Boolean{
    if(node==null)return true
    if(lower!=null && node.value<=lower || upper!=null && node.value>=upper)return false
    return valid(node.left,lower,node.value) && valid(node.right,node.value,upper)
}
fun search(root:Node?,value:Int):Node?{
    var n=root
    while(n!=null){if(n.value==value)return n;n=if(value<n.value)n.left else n.right}
    return null
}
fun insert(node:Node?,value:Int):Node{
    if(node==null)return Node(value)
    if(value<node.value)node.left=insert(node.left,value)
    else if(value>node.value)node.right=insert(node.right,value)
    return node
}
fun minimum(node:Node):Node{var n=node;while(true){val left=n.left?:return n;n=left}}
fun delete(node:Node?,value:Int):Node?{
    if(node==null)return null
    when{
        value<node.value->node.left=delete(node.left,value)
        value>node.value->node.right=delete(node.right,value)
        else->{if(node.left==null)return node.right;if(node.right==null)return node.left
            val successor=minimum(checkNotNull(node.right));node.value=successor.value;node.right=delete(node.right,successor.value)}
    }
    return node
}
fun balanced(node:Node?):Boolean{
    fun depth(n:Node?):Int{if(n==null)return 0;val a=depth(n.left);if(a<0)return -1;val b=depth(n.right);return if(b<0 || kotlin.math.abs(a-b)>1)-1 else 1+maxOf(a,b)}
    return depth(node)>=0
}
fun invert(n:Node?):Node?{if(n==null)return null;val oldLeft=n.left;n.left=invert(n.right);n.right=invert(oldLeft);return n}
/** Owning wrapper: callers replace subtree roots, including the whole root. */
class BST{
    var root:Node?=null
        private set
    fun insert(value:Int){root=insert(root,value)}
    fun delete(value:Int){root=delete(root,value)}
    fun contains(value:Int):Boolean=search(root,value)!=null
    fun values():List<Int> = inorder(root)
}
