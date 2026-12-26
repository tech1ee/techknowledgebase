package balancedtrees

/** Strict integer set; mutable identity nodes. Teaching implementation. */
class RedBlackTree {
    enum class Color { RED, BLACK }

    class Node(
        var key: Int,
        var color: Color = Color.RED,
        var left: Node? = null,
        var right: Node? = null,
        var parent: Node? = null
    )

    var root: Node? = null

    private fun leftRotate(x: Node) {
        val y = x.right ?: return
        x.right = y.left

        y.left?.parent = x
        y.parent = x.parent

        when {
            x.parent == null -> root = y
            x == x.parent?.left -> x.parent?.left = y
            else -> x.parent?.right = y
        }

        y.left = x
        x.parent = y
    }

    private fun rightRotate(y: Node) {
        val x = y.left ?: return
        y.left = x.right

        x.right?.parent = y
        x.parent = y.parent

        when {
            y.parent == null -> root = x
            y == y.parent?.right -> y.parent?.right = x
            else -> y.parent?.left = x
        }

        x.right = y
        y.parent = x
    }

    fun insert(key: Int) {
        val newNode = Node(key)

        var y: Node? = null
        var x = root

        while (x != null) {
            if (key == x.key) return
            y = x
            x = if (key < x.key) x.left else x.right
        }

        newNode.parent = y
        when {
            y == null -> root = newNode
            key < y.key -> y.left = newNode
            else -> y.right = newNode
        }

        fixInsert(newNode)
    }

    private fun fixInsert(node: Node) {
        var z = node

        while (z.parent?.color == Color.RED) {
            if (z.parent == z.parent?.parent?.left) {
                val uncle = z.parent?.parent?.right

                if (uncle?.color == Color.RED) {
                    
                    z.parent?.color = Color.BLACK
                    uncle.color = Color.BLACK
                    z.parent?.parent?.color = Color.RED
                    z = z.parent?.parent ?: break
                } else {
                    if (z == z.parent?.right) {
                        
                        z = z.parent ?: break
                        leftRotate(z)
                    }
                    
                    z.parent?.color = Color.BLACK
                    z.parent?.parent?.color = Color.RED
                    z.parent?.parent?.let { rightRotate(it) }
                }
            } else {
                
                val uncle = z.parent?.parent?.left

                if (uncle?.color == Color.RED) {
                    z.parent?.color = Color.BLACK
                    uncle.color = Color.BLACK
                    z.parent?.parent?.color = Color.RED
                    z = z.parent?.parent ?: break
                } else {
                    if (z == z.parent?.left) {
                        z = z.parent ?: break
                        rightRotate(z)
                    }
                    z.parent?.color = Color.BLACK
                    z.parent?.parent?.color = Color.RED
                    z.parent?.parent?.let { leftRotate(it) }
                }
            }
        }

        root?.color = Color.BLACK
    }

    fun values(): List<Int> {
        val result=mutableListOf<Int>()
        fun walk(n:Node?){if(n==null)return;walk(n.left);result.add(n.key);walk(n.right)}
        walk(root);return result
    }
    fun validate(): Int {
        check(root?.parent==null)
        check(root==null || root?.color==Color.BLACK)
        val seen=java.util.Collections.newSetFromMap(java.util.IdentityHashMap<Node,Boolean>())
        fun visit(n:Node?,parent:Node?,low:Int?,high:Int?):Int {
            if(n==null)return 0
            check(seen.add(n));check(n.parent===parent)
            check(low==null || n.key>low);check(high==null || n.key<high)
            if(n.color==Color.RED)check(n.left?.color!=Color.RED && n.right?.color!=Color.RED)
            val a=visit(n.left,n,low,n.key);val b=visit(n.right,n,n.key,high);check(a==b)
            return a+if(n.color==Color.BLACK)1 else 0
        }
        return visit(root,null,null,null)
    }
}

