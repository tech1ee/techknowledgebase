package conteststudy

import java.io.BufferedReader
import java.io.Reader
import java.io.Writer
import java.util.StringTokenizer

class Tokens(private val reader: BufferedReader) {
    private var line = StringTokenizer("")
    fun nextOrNull(): String? {
        while (!line.hasMoreTokens()) {
            val nextLine = reader.readLine() ?: return null
            line = StringTokenizer(nextLine)
        }
        return line.nextToken()
    }
    fun int(): Int = (nextOrNull() ?: error("Missing integer")).toInt()
}

fun prefixSums(values: IntArray): LongArray {
    require(values.size < Int.MAX_VALUE)
    val prefix = LongArray(values.size + 1)
    for (i in values.indices) prefix[i + 1] = prefix[i] + values[i].toLong()
    return prefix
}

fun rangeSum(prefix: LongArray, left: Int, right: Int): Long {
    require(prefix.isNotEmpty() && left >= 0 && left <= right && right < prefix.size)
    return prefix[right] - prefix[left]
}

// A deliberately specified teaching task, not a universal judge input format.
fun solveRanges(input: Reader, output: Writer) {
    val tokens = Tokens(input.buffered())
    val out = output.buffered()
    val tests = tokens.int()
    require(tests in 0..1_000)
    var totalWork = 0L
    repeat(tests) {
        val n = tokens.int()
        val q = tokens.int()
        require(n in 0..200_000 && q in 0..200_000)
        totalWork += n.toLong() + q
        require(totalWork <= 200_000)
        val prefix = prefixSums(IntArray(n) { tokens.int() })
        repeat(q) {
            val left = tokens.int()
            val right = tokens.int()
            out.write(rangeSum(prefix, left, right).toString())
            out.newLine()
        }
    }
    require(tokens.nextOrNull() == null) { "Unexpected trailing token" }
    out.flush()
}

fun main() = solveRanges(System.`in`.reader(), System.out.writer())

data class Compression(val ranks: IntArray, val coordinates: IntArray)

fun compress(values: IntArray): Compression {
    val coordinates = values.distinct().sorted().toIntArray()
    val rank = HashMap<Int, Int>()
    coordinates.forEachIndexed { index, value -> rank[value] = index }
    return Compression(IntArray(values.size) { rank.getValue(values[it]) }, coordinates)
}

fun firstFeasible(low: Long, high: Long, feasible: (Long) -> Boolean): Long? {
    require(0 <= low && low <= high)
    if (!feasible(high)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = left + (right - left) / 2
        if (feasible(middle)) right = middle else left = middle + 1
    }
    return left
}

fun minimumLargestGroupLoad(jobs: IntArray, maxGroups: Int): Long {
    require(maxGroups > 0 && jobs.all { it >= 0 })
    if (jobs.isEmpty()) return 0L
    val lower = jobs.max().toLong()
    val upper = jobs.sumOf { it.toLong() }
    return firstFeasible(lower, upper) { limit ->
        var groups = 1
        var load = 0L
        var possible = true
        for (job in jobs) {
            val weight = job.toLong()
            if (weight > limit) { possible = false; break }
            if (load > limit - weight) {
                groups++
                if (groups > maxGroups) { possible = false; break }
                load = weight
            } else load += weight
        }
        possible
    } ?: error("The total load must be feasible with one group")
}
