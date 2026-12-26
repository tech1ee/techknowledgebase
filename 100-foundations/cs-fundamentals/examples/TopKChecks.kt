package topk
import java.math.BigInteger
import java.util.PriorityQueue

fun main() {
    val names = mutableListOf<String>()
    fun verify(name: String, value: Boolean) { check(value) { name }; names.add(name) }
    fun rejects(block: () -> Unit): Boolean = try { block(); false } catch (_: IllegalArgumentException) { true }
    verify("heap original rank", findKthLargestHeap(intArrayOf(3, 2, 1, 5, 6, 4), 2) == 5)
    verify("rank includes equal occurrences", findKthLargestHeap(intArrayOf(5, 5, 4), 2) == 5)
    verify("zero rank rejected", rejects { findKthLargestHeap(intArrayOf(1), 0) })
    verify("oversized rank rejected", rejects { findKthLargestHeap(intArrayOf(1), 2) })
    val extreme = intArrayOf(Int.MIN_VALUE, 0, Int.MAX_VALUE)
    verify("native extreme heap order", findKthLargestHeap(extreme, 2) == 0)
    verify("quickselect original rank", findKthLargestQuickSelect(intArrayOf(3, 2, 1, 5, 6, 4), 2) == 5)
    verify("quickselect duplicate band", findKthLargestQuickSelect(IntArray(200) { 7 }, 100) == 7)
    verify("quickselect extreme order", findKthLargestQuickSelect(extreme.copyOf(), 3) == Int.MIN_VALUE)
    val invalid = intArrayOf(3, 1, 2)
    verify("rank check precedes mutation", rejects { findKthLargestQuickSelect(invalid, 0) } && invalid.contentEquals(intArrayOf(3, 1, 2)))
    val frequency = intArrayOf(1, 1, 1, 2, 2, 3)
    verify("frequency heap", topKFrequentHeap(frequency, 2).contentEquals(intArrayOf(1, 2)))
    verify("frequency buckets", topKFrequentBucket(frequency, 2).contentEquals(intArrayOf(1, 2)))
    verify("frequency zero", topKFrequentBucket(frequency, 0).isEmpty())
    verify("frequency unique bound", rejects { topKFrequentHeap(intArrayOf(1, 1), 2) })
    verify("frequency earliest tie", topKFrequentHeap(intArrayOf(9, 1), 1).contentEquals(intArrayOf(9)))
    verify("bucket earliest tie", topKFrequentBucket(intArrayOf(9, 1), 1).contentEquals(intArrayOf(9)))
    val points = arrayOf(intArrayOf(1, 3), intArrayOf(-2, 2), intArrayOf(5, -1))
    verify("closest canonical", kClosest(points, 2)[0].contentEquals(intArrayOf(-2, 2)))
    verify("distance beyond Long", exactDistance(Int.MIN_VALUE, Int.MIN_VALUE) == BigInteger.ONE.shiftLeft(63))
    verify("extreme distance ordering", kClosest(arrayOf(intArrayOf(Int.MIN_VALUE, Int.MIN_VALUE), intArrayOf(1, 0)), 1)[0][0] == 1)
    verify("point tie earliest", kClosest(arrayOf(intArrayOf(1, 0), intArrayOf(0, 1)), 1)[0][0] == 1)
    verify("point shape rejected", rejects { kClosest(arrayOf(intArrayOf(1)), 1) })
    val owned = kClosest(points, 1); points[1][0] = 99
    verify("point output owns coordinates", owned[0][0] == -2)
    val stream = KthLargest(3)
    verify("stream warmup one", stream.add(4) == null)
    verify("stream warmup two", stream.add(5) == null)
    verify("stream ready", stream.add(8) == 4)
    stream.add(2); stream.add(3)
    verify("stream new winner", stream.add(10) == 5 && stream.retained() == 3)
    verify("stream positive rank", rejects { KthLargest(0) })
    verify("codepoint frequency groups", frequencySort("K🙂K🙂a") == "KK🙂🙂a")
    verify("reorganization feasible", reorganizeOrNull("aaabc") != null)
    verify("reorganization impossible", reorganizeOrNull("aaaabc") == null)
    verify("empty is valid", reorganizeOrNull("") == "")
    verify("legacy failure adapter", reorganizeString("aaab") == "")
    var castFailed = false
    try { val queue = PriorityQueue<IntArray>(); queue.offer(intArrayOf(1)); queue.offer(intArrayOf(2)) }
    catch (_: ClassCastException) { castFailed = true }
    verify("array queue compiles but needs runtime comparator", castFailed)
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
