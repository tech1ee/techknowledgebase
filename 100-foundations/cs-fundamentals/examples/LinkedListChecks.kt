package linkedlists

private fun chain(vararg values: Int): Node<Int>? {
    var head: Node<Int>? = null
    for (i in values.indices.reversed()) head = Node(values[i], head)
    return head
}

private fun nodes(head: Node<Int>?): List<Node<Int>> {
    val result = mutableListOf<Node<Int>>()
    var current = head
    while (current != null) { result.add(current); current = current.next }
    return result
}

fun main() {
    val names = mutableListOf<String>()
    fun case(name: String, body: () -> Unit) { check(name !in names); body(); names.add(name) }
    fun illegal(body: () -> Unit) { check(runCatching(body).exceptionOrNull() is IllegalArgumentException) }
    case("empty chain invariants") { val a=LinkedChain<Int>(); a.validate(); check(a.size==0 && a.snapshot().isEmpty()) }
    case("head insertion ordering") { val a=LinkedChain<Int>(); a.addFirst(1); a.addFirst(2); a.validate(); check(a.snapshot()==listOf(2,1)) }
    case("tail insertion ordering") { val a=LinkedChain<Int>(); a.addLast(1); a.addLast(2); a.validate(); check(a.snapshot()==listOf(1,2)) }
    case("mixed end insertion") { val a=LinkedChain<Int>(); a.addLast(2); a.addFirst(1); a.addLast(3); a.validate(); check(a.snapshot()==listOf(1,2,3)) }
    case("null payload removal decrements size") { val a=LinkedChain<Int?>(); a.addLast(null); check(a.removeFirst()==null); a.validate(); check(a.size==0) }
    case("null value removal is not absence") { val a=LinkedChain<Int?>(); a.addLast(null); a.addLast(2); check(a.removeFirstValue(null)); a.validate(); check(a.snapshot()==listOf(2)) }
    case("empty removal throws") { check(runCatching { LinkedChain<Int>().removeFirst() }.exceptionOrNull() is NoSuchElementException) }
    case("last removal then append resets tail") { val a=LinkedChain<Int>(); a.addLast(1); a.removeFirst(); a.addLast(2); a.validate(); check(a.snapshot()==listOf(2)) }
    case("remove first matching value only") { val a=LinkedChain<Int>(); listOf(1,2,1).forEach(a::addLast); check(a.removeFirstValue(1)); a.validate(); check(a.snapshot()==listOf(2,1)) }
    case("remove tail then append") { val a=LinkedChain<Int>(); listOf(1,2).forEach(a::addLast); check(a.removeFirstValue(2)); a.addLast(3); a.validate(); check(a.snapshot()==listOf(1,3)) }
    case("remove absent value unchanged") { val a=LinkedChain<Int>(); a.addFirst(1); check(!a.removeFirstValue(2)); a.validate(); check(a.size==1) }
    case("remove sole matching node") { val a=LinkedChain<Int>(); a.addFirst(1); check(a.removeFirstValue(1)); a.validate(); check(a.size==0) }
    case("indexed access valid and nullable") { val a=LinkedChain<Int?>(); a.addLast(null); a.addLast(7); check(a[0]==null && a[1]==7) }
    case("negative index refused") { check(runCatching { LinkedChain<Int>()[-1] }.exceptionOrNull() is IndexOutOfBoundsException) }
    case("size index refused") { val a=LinkedChain<Int>(); a.addFirst(1); check(runCatching{a[1]}.exceptionOrNull() is IndexOutOfBoundsException) }
    case("container reverse updates both ends") { val a=LinkedChain<Int>(); listOf(1,2,3).forEach(a::addLast); a.reverse(); a.addLast(0); a.validate(); check(a.snapshot()==listOf(3,2,1,0)) }
    case("empty reverse preserves invariants") { val a=LinkedChain<Int>(); a.reverse(); a.validate() }
    case("snapshot is independent outer list") { val a=LinkedChain<Int>(); a.addLast(1); val saved=a.snapshot(); a.addLast(2); check(saved==listOf(1)) }
    case("snapshot payload remains shared") { val payload=mutableListOf(1); val a=LinkedChain<MutableList<Int>>(); a.addLast(payload); val saved=a.snapshot(); payload.add(2); check(saved[0]==listOf(1,2)) }
    case("clear and refill") { val a=LinkedChain<Int>(); a.addFirst(1); a.clear(); a.validate(); a.addLast(2); a.validate(); check(a.snapshot()==listOf(2)) }
    case("bounded mixed-operation list oracle") {
        // Every length-five trace over six operations; many states remain one case.
        for (encoded in 0 until 7776) {
            var code=encoded
            val a=LinkedChain<Int?>(); val expected=mutableListOf<Int?>()
            repeat(5) { step ->
                when(code%6) {
                    0 -> { val v=if(step%2==0)null else step; a.addFirst(v); expected.add(0,v) }
                    1 -> { a.addLast(step); expected.add(step) }
                    2 -> if(expected.isEmpty()) check(runCatching{a.removeFirst()}.exceptionOrNull() is NoSuchElementException)
                         else check(a.removeFirst()==expected.removeAt(0))
                    3 -> { check(a.removeFirstValue(null)==expected.remove(null)) }
                    4 -> { a.reverse(); expected.reverse() }
                    5 -> { a.clear(); expected.clear() }
                }
                code/=6; a.validate(); check(a.size==expected.size && a.snapshot()==expected)
                for(i in expected.indices)check(a[i]==expected[i])
            }
        }
    }
    case("node identity differs from equal payload") { val a=Node(1); val b=Node(1); check(a !== b && firstSharedNode(a,b)==null) }
    case("raw reversal preserves every node identity") {
        val head=chain(1,2,3); val before=nodes(head); val after=reverse(head)
        check(nodes(after)==before.reversed()); check(head?.next==null)
    }
    case("raw reversal twice restores links") { val head=chain(1,2,3); val before=nodes(head); check(nodes(reverse(reverse(head)))==before) }
    case("raw empty and singleton reversal") { check(reverse<Int>(null)==null); val a=Node(9); check(reverse(a)===a && a.next==null) }
    case("raw reversal cycle refused before mutation") { val a=Node(1); a.next=a; illegal{reverse(a)}; check(a.next===a) }
    case("external shared-tail alias observes relinking") {
        val shared=Node(2,Node(3)); val first=Node(1,shared); val other=Node(9,shared)
        reverse(first); check(boundedWalk(other,4)==listOf(9,2,1))
    }
    case("middle empty") { check(middle<Int>(null)==null) }
    case("middle odd and second-even identity") {
        val odd=chain(1,2,3,4,5); check(middle(odd)===odd?.next?.next)
        val even=chain(1,2,3,4); check(middle(even)===even?.next?.next)
    }
    case("middle bounded indexed-node oracle") {
        for(n in 1..30) { val head=chain(*IntArray(n){it}); check(middle(head)===nodes(head)[n/2]) }
    }
    case("middle cycle refused") { val a=Node(1); a.next=a; illegal{middle(a)} }
    case("cycle absent including duplicate values") { check(cycleEntry(chain(1,1,1))==null && cycleEntry<Int>(null)==null) }
    case("self cycle entry identity") { val a=Node(1); a.next=a; check(cycleEntry(a)===a) }
    case("cycle mu and lambda bounded identity oracle") {
        for(mu in 0..8)for(lambda in 1..8) {
            val a=List(mu+lambda){Node(1)}
            for(i in 0 until a.lastIndex)a[i].next=a[i+1]
            a.last().next=a[mu]
            val seen=mutableSetOf<Node<Int>>(); var cursor:Node<Int>?=a[0]
            while(cursor!=null && seen.add(cursor))cursor=cursor.next
            check(cursor===a[mu] && cycleEntry(a[0])===cursor)
        }
    }
    case("bounded walk terminates on ring") { val a=Node(1); val b=Node(2); a.next=b; b.next=a; check(boundedWalk(a,5)==listOf(1,2,1,2,1)) }
    case("bounded walk stops at null") { check(boundedWalk(chain(1,2),5)==listOf(1,2)) }
    case("bounded walk zero and invalid") { check(boundedWalk(chain(1),0).isEmpty()); illegal{boundedWalk(chain(1),-1)} }
    case("intersection shared tail identity") { val shared=chain(3,4); check(firstSharedNode(Node(1,shared),Node(2,Node(9,shared)))===shared) }
    case("intersection same head and empty") { val a=chain(1,2); check(firstSharedNode(a,a)===a && firstSharedNode(a,null)==null) }
    case("intersection disjoint equal sequences") { check(firstSharedNode(chain(1,2),chain(1,2))==null) }
    case("intersection cycle refused") { val a=Node(1); a.next=a; illegal{firstSharedNode(a,chain(1))} }
    case("merge sorted values and same node set") {
        val a=chain(1,3,5); val b=chain(2,4,6); val before=nodes(a)+nodes(b)
        val merged=mergeSortedOwned(a,b); check(boundedWalk(merged,7)==listOf(1,2,3,4,5,6))
        check(nodes(merged).toSet()==before.toSet() && cycleEntry(merged)==null)
    }
    case("merge equal keys prefer first-chain identity") { val a=Node(1); val b=Node(1); val result=mergeSortedOwned(a,b); check(result===a && result.next===b) }
    case("merge empty cases") { check(mergeSortedOwned(null,null)==null); val a=chain(1); check(mergeSortedOwned(null,a)===a) }
    case("merge shared tail refused without rewiring") {
        val shared=Node(3); val a=Node(1,shared); val b=Node(2,shared)
        illegal{mergeSortedOwned(a,b)}; check(a.next===shared && b.next===shared && shared.next==null)
    }
    case("merge unsorted input refused") { val a=chain(2,1); illegal{mergeSortedOwned(a,chain(3))}; check(boundedWalk(a,3)==listOf(2,1)) }
    case("merge cycle input refused") { val a=Node(1); a.next=a; illegal{mergeSortedOwned(a,null)}; check(a.next===a) }
    case("merge bounded sorted-array oracle") {
        for(n in 0..12)for(m in 0..12) {
            val x=IntArray(n){it/2}; val y=IntArray(m){it/3}
            val merged=mergeSortedOwned(chain(*x),chain(*y))
            check(boundedWalk(merged,n+m+1)==(x+y).sorted())
        }
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
