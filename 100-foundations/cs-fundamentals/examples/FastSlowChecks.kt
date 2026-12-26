package fastslow

fun main() {
    val names = mutableListOf<String>()
    fun verify(name: String, value: Boolean) { check(value) { name }; names.add(name) }
    fun chain(vararg values: Int): List<ListNode> {
        val items = values.map { ListNode(it) }
        for (i in 0 until items.lastIndex) items[i].next = items[i + 1]
        return items
    }
    fun sameLinks(items: List<ListNode>, links: List<ListNode?>): Boolean =
        items.indices.all { items[it].next === links[it] }
    verify("empty no cycle", !hasCycle(null))
    verify("empty no entry", detectCycle(null) == null)
    verify("empty middle", middleNode(null) == null)
    val one = ListNode(7)
    verify("terminal singleton", !hasCycle(one))
    one.next = one
    verify("singleton self-loop", hasCycle(one))
    verify("singleton cycle entry identity", detectCycle(one) === one)
    val equal = chain(7, 7, 7, 7)
    verify("equal payloads do not form a cycle", !hasCycle(equal[0]))
    verify("second even middle", middleNode(equal[0]) === equal[2])
    verify("first even middle", middleNode(equal[0], true) === equal[1])
    val odd = chain(1, 2, 3, 4, 5)
    verify("odd middle", middleNode(odd[0]) === odd[2])
    odd.last().next = odd[2]
    verify("canonical meeting identity", meetingNode(odd[0]) === odd[3])
    verify("canonical entry identity", detectCycle(odd[0]) === odd[2])
    var rejected = false
    try { middleNode(odd[0]) } catch (_: IllegalArgumentException) { rejected = true }
    verify("cyclic middle rejected", rejected)
    val links = odd.map { it.next }
    rejected = false
    try { isPalindrome(odd[0]) } catch (_: IllegalArgumentException) { rejected = true }
    verify("cyclic palindrome rejected before mutation", rejected && sameLinks(odd, links))
    verify("happy nineteen", isHappy(19))
    verify("unhappy two", !isHappy(2))
    verify("happy fixed point", isHappy(1))
    verify("maximum Int digit arithmetic", !isHappy(Int.MAX_VALUE))
    rejected = false
    try { isHappy(0) } catch (_: IllegalArgumentException) { rejected = true }
    verify("zero rejected", rejected)
    rejected = false
    try { isHappy(Int.MIN_VALUE) } catch (_: IllegalArgumentException) { rejected = true }
    verify("negative rejected before digit loop", rejected)
    verify("empty palindrome", isPalindrome(null))
    val match = chain(1, 2, 3, 2, 1)
    val matchLinks = match.map { it.next }
    verify("odd palindrome and exact restoration", isPalindrome(match[0]) && sameLinks(match, matchLinks))
    val mismatch = chain(1, 2, 3, 4, 1)
    val mismatchLinks = mismatch.map { it.next }
    verify("mismatch also restores every link", !isPalindrome(mismatch[0]) && sameLinks(mismatch, mismatchLinks))
    val pair = chain(1, 1)
    verify("two-node palindrome", isPalindrome(pair[0]) && pair[0].next === pair[1])
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
