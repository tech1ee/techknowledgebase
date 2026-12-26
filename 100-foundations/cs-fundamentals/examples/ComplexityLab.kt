package complexitylab

// A bounded teaching container: exact doubling is this class's declared policy.
class CountedArray(private val maxCapacity: Int = 1024) {
    init {
        require(maxCapacity > 0 && maxCapacity and (maxCapacity - 1) == 0)
    }
    private var data = IntArray(1)
    var size = 0
        private set
    var copies = 0L
        private set
    var lastCost = 0
        private set
    val capacity: Int get() = data.size

    fun add(value: Int) {
        check(size < maxCapacity) { "Teaching capacity limit reached" }
        var moved = 0
        if (size == data.size) {
            val expanded = IntArray(data.size * 2)
            for (index in 0 until size) {
                expanded[index] = data[index]
                moved++
            }
            data = expanded
        }
        data[size++] = value
        copies += moved
        lastCost = moved + 1
    }

    fun snapshot(): IntArray = data.copyOf(size)
}

fun removeFront(list: java.util.ArrayList<Int>): Int {
    val count = list.size
    repeat(count) { list.removeAt(0) }
    return count
}

fun removeBack(list: java.util.ArrayList<Int>): Int {
    val count = list.size
    repeat(count) { list.removeAt(list.lastIndex) }
    return count
}

fun concatenated(n: Int): String {
    require(n >= 0)
    var result = ""
    repeat(n) { result += "a" }
    return result
}

fun built(n: Int): String {
    require(n >= 0)
    return buildString { repeat(n) { append('a') } }
}

fun main() {
    var checks = 0
    fun verify(condition: Boolean) { check(condition); checks++ }
    val values = CountedArray(128)
    verify(values.size == 0 && values.capacity == 1)
    for (i in 0 until 9) values.add(i)
    verify(values.size == 9 && values.capacity == 16)
    verify(values.copies == 15L && values.lastCost == 9)
    verify(values.snapshot().contentEquals(IntArray(9) { it }))
    val snapshot = values.snapshot(); snapshot[0] = -1
    verify(values.snapshot()[0] == 0)
    for (n in 10..65) values.add(n - 1)
    verify(values.lastCost == 65)
    verify(values.copies + values.size < 3L * values.size)
    val front = arrayListOf(1, 2, 3, 4)
    verify(removeFront(front) == 4 && front.isEmpty())
    val back = arrayListOf(1, 2, 3, 4)
    verify(removeBack(back) == 4 && back.isEmpty())
    verify(removeFront(arrayListOf()) == 0)
    verify(concatenated(8) == built(8) && built(8) == "aaaaaaaa")
    verify(concatenated(0) == "" && built(0) == "")
    verify(runCatching { concatenated(-1) }.exceptionOrNull() is IllegalArgumentException)
    verify(runCatching { CountedArray(3) }.exceptionOrNull() is IllegalArgumentException)
    val bounded = CountedArray(1); bounded.add(7)
    verify(runCatching { bounded.add(8) }.exceptionOrNull() is IllegalStateException)
    verify(bounded.snapshot().contentEquals(intArrayOf(7)))
    println("{\"named_Kotlin_conditions\":$checks}")
}
