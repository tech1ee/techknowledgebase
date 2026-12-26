package balancedtrees

/** Strict integer set; mutable identity nodes. Teaching implementation. */
class AVLTree {
    class Node(
        var key: Int,
        var left: Node? = null,
        var right: Node? = null,
        var height: Int = 1
    )

    var root: Node? = null

    private fun height(node: Node?): Int = node?.height ?: 0

    private fun balanceFactor(node: Node?): Int =
        height(node?.left) - height(node?.right)

    private fun updateHeight(node: Node) {
        node.height = 1 + maxOf(height(node.left), height(node.right))
    }

    private fun rightRotate(y: Node): Node {
        val x = y.left!!
        val T2 = x.right

        x.right = y
        y.left = T2

        updateHeight(y)
        updateHeight(x)
        return x
    }

    private fun leftRotate(x: Node): Node {
        val y = x.right!!
        val T2 = y.left

        y.left = x
        x.right = T2

        updateHeight(x)
        updateHeight(y)
        return y
    }

    private fun balance(node: Node): Node {
        updateHeight(node)
        val bf = balanceFactor(node)

        if (bf > 1 && balanceFactor(node.left) >= 0) {
            return rightRotate(node)
        }

        if (bf > 1 && balanceFactor(node.left) < 0) {
            node.left = leftRotate(node.left!!)
            return rightRotate(node)
        }

        if (bf < -1 && balanceFactor(node.right) <= 0) {
            return leftRotate(node)
        }

        if (bf < -1 && balanceFactor(node.right) > 0) {
            node.right = rightRotate(node.right!!)
            return leftRotate(node)
        }

        return node
    }

    fun insert(key: Int) {
        root = insertRec(root, key)
    }

    private fun insertRec(node: Node?, key: Int): Node {
        if (node == null) return Node(key)

        when {
            key < node.key -> node.left = insertRec(node.left, key)
            key > node.key -> node.right = insertRec(node.right, key)
            else -> return node  
        }

        return balance(node)
    }

    fun delete(key: Int) { root = deleteRec(root, key) }
    private fun deleteRec(node: Node?, key: Int): Node? {
        if (node == null) return null
        when {
            key < node.key -> node.left = deleteRec(node.left, key)
            key > node.key -> node.right = deleteRec(node.right, key)
            else -> {
                if (node.left == null) return node.right
                if (node.right == null) return node.left
                var successor = checkNotNull(node.right)
                while (successor.left != null) successor = checkNotNull(successor.left)
                node.key = successor.key
                node.right = deleteRec(node.right, successor.key)
            }
        }
        return balance(node)
    }
    fun values(): List<Int> {
        val result=mutableListOf<Int>()
        fun walk(n:Node?){if(n==null)return;walk(n.left);result.add(n.key);walk(n.right)}
        walk(root);return result
    }
    fun validate(): Int {
        fun visit(n:Node?,low:Int?,high:Int?):Int {
            if(n==null)return 0
            check(low==null || n.key>low);check(high==null || n.key<high)
            val a=visit(n.left,low,n.key);val b=visit(n.right,n.key,high)
            check(kotlin.math.abs(a-b)<=1);check(n.height==1+maxOf(a,b))
            return n.height
        }
        return visit(root,null,null)
    }
}

