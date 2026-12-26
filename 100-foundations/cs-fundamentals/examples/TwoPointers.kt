package pointerpatterns

// Inputs must remain stable during each read-only scan; sortedness is a precondition.
fun pairSorted(a: IntArray, target: Long): IntArray? {
    var left = 0; var right = a.lastIndex
    while (left < right) {
        val sum = a[left].toLong() + a[right].toLong()
        when { sum == target -> return intArrayOf(left, right); sum < target -> left++; else -> right-- }
    }
    return null
}
fun twoSum(a: IntArray, target: Long): IntArray =
    pairSorted(a, target)?.let { intArrayOf(it[0] + 1, it[1] + 1) } ?: intArrayOf(-1, -1)

fun pairUnsorted(a: IntArray, target: Long): IntArray? {
    if (target < 2L * Int.MIN_VALUE || target > 2L * Int.MAX_VALUE) return null
    val seen = mutableMapOf<Long, Int>()
    for ((j, value) in a.withIndex()) {
        val i = seen[target - value.toLong()]
        if (i != null) return intArrayOf(i, j)
        seen.putIfAbsent(value.toLong(), j)
    }
    return null
}
fun threeSum(input: IntArray): List<List<Int>> {
    val a = input.sortedArray()
    val result = mutableListOf<List<Int>>()
    for (i in 0 until a.size - 2) {
        if (i > 0 && a[i] == a[i - 1]) continue
        if (a[i] > 0) break
        var left = i + 1; var right = a.lastIndex
        while (left < right) {
            val sum = a[i].toLong() + a[left].toLong() + a[right].toLong()
            when {
                sum < 0L -> left++
                sum > 0L -> right--
                else -> {
                    result.add(listOf(a[i], a[left], a[right]))
                    val low = a[left]; val high = a[right]
                    while (left < right && a[left] == low) left++
                    while (left < right && a[right] == high) right--
                }
            }
        }
    }
    return result
}
fun maxArea(a: IntArray): Long {
    require(a.all { it >= 0 })
    var left = 0; var right = a.lastIndex; var best = 0L
    while (left < right) {
        best = maxOf(best, (right - left).toLong() * minOf(a[left], a[right]).toLong())
        if (a[left] <= a[right]) left++ else right--
    }
    return best
}
fun trap(a: IntArray): Long {
    require(a.all { it >= 0 })
    var left = 0; var right = a.lastIndex
    var leftMax = 0; var rightMax = 0; var total = 0L
    while (left <= right) {
        leftMax = maxOf(leftMax, a[left]); rightMax = maxOf(rightMax, a[right])
        if (leftMax <= rightMax) { total += leftMax.toLong() - a[left]; left++ }
        else { total += rightMax.toLong() - a[right]; right-- }
    }
    return total
}
fun removeDuplicates(a: IntArray, copies: Int = 1): Int {
    require(copies >= 0)
    if (copies == 0) return 0
    var write = 0
    for (read in a.indices) {
        if (write < copies || a[read] != a[write - copies]) { a[write] = a[read]; write++ }
    }
    return write
}
fun moveZeroes(a: IntArray) {
    var write = 0
    for (read in a.indices) if (a[read] != 0) { a[write] = a[read]; write++ }
    while (write < a.size) { a[write] = 0; write++ }
}
fun moveZeroesOnePass(a: IntArray) {
    var write = 0
    for (read in a.indices) if (a[read] != 0) {
        val saved = a[write]; a[write] = a[read]; a[read] = saved; write++
    }
}
fun asciiPalindrome(text: String): Boolean {
    fun kept(c: Char): Boolean = c in 'a'..'z' || c in 'A'..'Z' || c in '0'..'9'
    var left = 0; var right = text.lastIndex
    while (left < right) {
        while (left < right && !kept(text[left])) left++
        while (left < right && !kept(text[right])) right--
        if (text[left].lowercaseChar() != text[right].lowercaseChar()) return false
        left++; right--
    }
    return true
}
class Node(val value: Int, var next: Node? = null)
fun cycleEntry(head: Node?): Node? {
    var slow = head; var fast = head
    while (fast?.next != null) {
        slow = slow?.next; fast = fast.next?.next
        if (slow === fast) {
            var first = head
            while (first !== slow) { first = first?.next; slow = slow?.next }
            return first
        }
    }
    return null
}
fun hasCycle(head: Node?): Boolean = cycleEntry(head) != null
fun middleNode(head: Node?): Node? {
    require(!hasCycle(head)) { "Acyclic input required" }
    var slow = head; var fast = head
    while (fast?.next != null) { slow = slow?.next; fast = fast.next?.next }
    return slow
}
private fun reverse(head: Node?): Node? {
    var previous: Node? = null; var current = head
    while (current != null) { val following = current.next; current.next = previous; previous = current; current = following }
    return previous
}
fun palindromeList(head: Node?): Boolean {
    require(!hasCycle(head)) { "Acyclic owned input required" }
    if (head?.next == null) return true
    var split: Node = head; var fast: Node? = head
    while (fast?.next?.next != null) { split = checkNotNull(split.next); fast = fast.next?.next }
    val second = reverse(split.next)
    split.next = second
    try {
        var first: Node? = head; var other = second
        while (other != null) {
            if (first?.value != other.value) return false
            first = first.next; other = other.next
        }
        return true
    } finally { split.next = reverse(second) }
}
fun main() {
    check(twoSum(intArrayOf(2, 7, 11, 15), 9).contentEquals(intArrayOf(1, 2)))
    check(pairUnsorted(intArrayOf(7, 2), 9)?.contentEquals(intArrayOf(0, 1)) == true)
    check(threeSum(intArrayOf(-1, 0, 1, 2, -1, -4)) == listOf(listOf(-1, -1, 2), listOf(-1, 0, 1)))
    check(maxArea(intArrayOf(1, 8, 6, 2, 5, 4, 8, 3, 7)) == 49L)
    check(trap(intArrayOf(0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1)) == 6L)
    val a = intArrayOf(1, 1, 2, 2, 3); check(removeDuplicates(a) == 3 && a.take(3) == listOf(1, 2, 3))
    val first = Node(1, Node(2, Node(1))); val next = first.next
    check(palindromeList(first) && first.next === next && next?.next?.value == 1)
    check(asciiPalindrome("A man, a plan, a canal: Panama"))
    println("8 Kotlin two-pointer main assertions passed")
}
