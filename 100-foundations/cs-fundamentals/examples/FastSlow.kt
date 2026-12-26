package fastslow

class ListNode(val value: Int, var next: ListNode? = null)

fun meetingNode(head: ListNode?): ListNode? {
    var slow = head
    var fast = head
    while (fast != null && fast.next != null) {
        slow = slow?.next
        fast = fast.next?.next
        if (slow === fast) return slow
    }
    return null
}

fun hasCycle(head: ListNode?): Boolean = meetingNode(head) != null

fun detectCycle(head: ListNode?): ListNode? {
    var meeting = meetingNode(head) ?: return null
    var cursor = head
    while (cursor !== meeting) {
        cursor = cursor?.next
        meeting = meeting.next!!
    }
    return cursor
}

// Empty -> null; an even list returns its second middle by default.
fun middleNode(head: ListNode?, first: Boolean = false): ListNode? {
    require(!hasCycle(head)) { "finite acyclic list required" }
    var slow = head
    var fast = head
    while (fast != null && fast.next != null) {
        if (first && fast.next?.next == null) break
        slow = slow?.next
        fast = fast.next?.next
    }
    return slow
}

private fun digitSquares(n: Int): Int {
    var number = n
    var sum = 0
    while (number > 0) {
        val digit = number % 10
        sum += digit * digit
        number /= 10
    }
    return sum
}

fun isHappy(n: Int): Boolean {
    require(n > 0) { "positive decimal integer required" }
    var slow = n
    var fast = n
    do {
        slow = digitSquares(slow)
        fast = digitSquares(digitSquares(fast))
    } while (slow != fast)
    return slow == 1
}

private fun reverse(head: ListNode?): ListNode? {
    var previous: ListNode? = null
    var current = head
    while (current != null) {
        val following = current.next
        current.next = previous
        previous = current
        current = following
    }
    return previous
}

// Temporary mutation requires exclusive access, including through aliases.
fun isPalindrome(head: ListNode?): Boolean {
    val split = middleNode(head, first = true) ?: return true
    val second = reverse(split.next)
    split.next = second
    try {
        var left = head
        var right = second
        while (right != null) {
            if (left?.value != right.value) return false
            left = left.next
            right = right.next
        }
        return true
    } finally {
        split.next = reverse(second)
    }
}

fun main() {
    val nodes = (1..5).map { ListNode(it) }
    for (i in 0 until nodes.lastIndex) nodes[i].next = nodes[i + 1]
    check(!hasCycle(nodes[0]))
    check(middleNode(nodes[0]) === nodes[2])
    nodes.last().next = nodes[2]
    check(hasCycle(nodes[0]))
    check(detectCycle(nodes[0]) === nodes[2])
    check(isHappy(19) && !isHappy(2))
    check(middleNode(ListNode(1, ListNode(2)))?.value == 2)
    val a = ListNode(1, ListNode(2, ListNode(2, ListNode(1))))
    val oldSecond = a.next
    check(isPalindrome(a))
    check(a.next === oldSecond && a.next?.next?.next?.value == 1)
    println("8 Kotlin fast-slow main assertions passed")
}
