package linkedlists

// Ordinary class: graph algorithms compare node identity, not payload equality.
class Node<T>(var value: T, var next: Node<T>? = null)

fun <T> cycleEntry(head: Node<T>?): Node<T>? {
    var slow = head
    var fast = head
    while (true) {
        fast = fast?.next?.next ?: return null
        slow = slow?.next
        if (slow === fast) break
    }
    var fromHead = head
    while (fromHead !== slow) {
        fromHead = fromHead?.next
        slow = slow?.next
    }
    return fromHead
}

private fun <T> reverseUnchecked(head: Node<T>?): Node<T>? {
    var previous: Node<T>? = null
    var current = head
    while (current != null) {
        val following = current.next
        current.next = previous
        previous = current
        current = following
    }
    return previous
}

fun <T> reverse(head: Node<T>?): Node<T>? {
    require(cycleEntry(head) == null) { "Expected an acyclic chain" }
    return reverseUnchecked(head)
}

fun <T> middle(head: Node<T>?): Node<T>? {
    require(cycleEntry(head) == null)
    var slow = head
    var fast = head
    while (fast?.next != null) {
        slow = slow?.next
        fast = fast.next?.next
    }
    return slow // second middle for an even nonempty chain
}

fun <T> boundedWalk(head: Node<T>?, steps: Int): List<T> {
    require(steps >= 0)
    val result = mutableListOf<T>()
    var current = head
    repeat(steps) {
        val node = current ?: return result
        result.add(node.value)
        current = node.next
    }
    return result
}

fun <T> firstSharedNode(first: Node<T>?, second: Node<T>?): Node<T>? {
    require(cycleEntry(first) == null && cycleEntry(second) == null)
    fun length(head: Node<T>?): Long {
        var count = 0L
        var current = head
        while (current != null) { count++; current = current.next }
        return count
    }
    var a = first
    var b = second
    var difference = length(first) - length(second)
    while (difference > 0) { a = a?.next; difference-- }
    while (difference < 0) { b = b?.next; difference++ }
    while (a !== b) { a = a?.next; b = b?.next }
    return a
}

fun mergeSortedOwned(first: Node<Int>?, second: Node<Int>?): Node<Int>? {
    require(cycleEntry(first) == null && cycleEntry(second) == null)
    fun checkedTail(head: Node<Int>?): Node<Int>? {
        var current = head
        while (current?.next != null) {
            require(current.value <= checkNotNull(current.next).value)
            current = current.next
        }
        return current
    }
    val firstTail = checkedTail(first)
    val secondTail = checkedTail(second)
    require(firstTail == null || secondTail == null || firstTail !== secondTail) {
        "Input chains must not share nodes"
    }
    val dummy = Node(0)
    var tail = dummy
    var a = first
    var b = second
    while (a != null && b != null) {
        if (a.value <= b.value) { tail.next = a; a = a.next }
        else { tail.next = b; b = b.next }
        tail = checkNotNull(tail.next)
    }
    tail.next = a ?: b
    return dummy.next
}

class LinkedChain<T> {
    private var head: Node<T>? = null
    private var tail: Node<T>? = null
    var size: Int = 0
        private set

    fun addFirst(value: T) {
        check(size < Int.MAX_VALUE)
        val node = Node(value, head)
        head = node
        if (tail == null) tail = node
        size++
    }

    fun addLast(value: T) {
        check(size < Int.MAX_VALUE)
        val node = Node(value)
        if (tail == null) head = node else checkNotNull(tail).next = node
        tail = node
        size++
    }

    fun removeFirst(): T {
        val removed = head ?: throw NoSuchElementException("Empty chain")
        head = removed.next
        removed.next = null
        size--
        if (head == null) tail = null
        return removed.value
    }

    fun removeFirstValue(value: T): Boolean {
        var previous: Node<T>? = null
        var current = head
        while (current != null) {
            if (current.value == value) {
                if (previous == null) head = current.next else previous.next = current.next
                if (tail === current) tail = previous
                current.next = null
                size--
                return true
            }
            previous = current
            current = current.next
        }
        return false
    }

    operator fun get(index: Int): T {
        if (index < 0 || index >= size) throw IndexOutOfBoundsException("index=$index size=$size")
        var current = head
        repeat(index) { current = current?.next }
        return checkNotNull(current).value
    }

    fun reverse() {
        val oldHead = head
        head = reverseUnchecked(head)
        tail = oldHead
    }

    fun clear() { head = null; tail = null; size = 0 }

    fun snapshot(): List<T> = boundedWalk(head, size)

    fun validate() {
        check(cycleEntry(head) == null)
        var count = 0L
        var last: Node<T>? = null
        var current = head
        while (current != null) { count++; last = current; current = current.next }
        check(count == size.toLong())
        check(last === tail)
        check((head == null) == (tail == null) && (size == 0) == (head == null))
        check(tail?.next == null)
    }
}
