package arraysstrings

private fun arrays(alphabet: IntArray, maxLength: Int): List<IntArray> {
    val result = mutableListOf(IntArray(0))
    var level = listOf(IntArray(0))
    repeat(maxLength) {
        level = level.flatMap { previous -> alphabet.map { previous + it } }
        result.addAll(level)
    }
    return result
}

private fun strings(alphabet: List<String>, maxLength: Int): List<String> {
    val result = mutableListOf("")
    var level = listOf("")
    repeat(maxLength) {
        level = level.flatMap { previous -> alphabet.map { previous + it } }
        result.addAll(level)
    }
    return result
}

private fun shortestReference(values: IntArray, target: Long): Int {
    var result = 0
    for (start in values.indices) {
        var total = 0L
        for (end in start until values.size) {
            total += values[end].toLong()
            if (total >= target) {
                val length = end - start + 1
                if (result == 0 || length < result) result = length
            }
        }
    }
    return result
}

private fun countReference(values: IntArray, target: Int): Long {
    var result = 0L
    for (start in values.indices) {
        var total = 0L
        for (end in start until values.size) {
            total += values[end].toLong()
            if (total == target.toLong()) result++
        }
    }
    return result
}

fun main() {
    val names = mutableListOf<String>()
    fun case(name: String, body: () -> Unit) {
        check(name !in names)
        body()
        names.add(name)
    }
    fun refused(body: () -> Unit) { check(runCatching(body).exceptionOrNull() is IllegalArgumentException) }

    case("array alias mutates same storage") {
        val a = intArrayOf(1, 2); val b = a; b[0] = 9
        check(a[0] == 9 && a === b)
    }
    case("array copy separates outer storage") {
        val a = intArrayOf(1, 2); val b = a.copyOf(); b[0] = 9
        check(a[0] == 1 && a !== b)
    }
    case("outer copy still shares nested rows") {
        val a = arrayOf(intArrayOf(1)); val b = a.copyOf(); b[0][0] = 8
        check(a[0][0] == 8)
    }
    case("per-row copy separates nested rows") {
        val a = arrayOf(intArrayOf(1)); val b = a.map { it.copyOf() }.toTypedArray(); b[0][0] = 8
        check(a[0][0] == 1)
    }
    case("array content equality differs from reference equality") {
        val a = intArrayOf(1); val b = intArrayOf(1)
        check(a !== b && a.contentEquals(b))
    }
    case("read-only list view observes owner mutation") {
        val owner = mutableListOf(1); val view: List<Int> = owner; owner[0] = 9
        check(view[0] == 9)
    }
    case("negative JVM array index refused") {
        check(runCatching { intArrayOf(1)[-1] }.exceptionOrNull() is IndexOutOfBoundsException)
    }
    case("size JVM array index refused") {
        check(runCatching { intArrayOf(1)[1] }.exceptionOrNull() is IndexOutOfBoundsException)
    }
    case("palindrome ordinary and empty") { check(isPalindromeUnits("racecar") && isPalindromeUnits("") && !isPalindromeUnits("ab")) }
    case("palindrome unit versus codepoint") { check(!isPalindromeUnits("😀a😀") && isPalindromeCodePoints("😀a😀")) }
    case("palindrome exact case policy") { check(!isPalindromeCodePoints("Aa")) }
    case("compaction empty") { check(compactSorted(intArrayOf()) == 0) }
    case("compaction worked prefix") {
        val a = intArrayOf(1, 1, 2, 2, 3, 4, 4); val n = compactSorted(a)
        check(n == 4 && a.take(n) == listOf(1, 2, 3, 4) && a.size == 7)
    }
    case("compaction bounded sorted oracle") {
        for (raw in arrays(intArrayOf(-1, 0, 1), 6)) {
            val a = raw.sortedArray(); val expected = a.distinct(); val n = compactSorted(a)
            check(a.take(n) == expected)
        }
    }
    case("compaction invalid input unchanged") {
        val a = intArrayOf(2, 1); refused { compactSorted(a) }; check(a.contentEquals(intArrayOf(2, 1)))
    }
    case("merge worked example") {
        val a = intArrayOf(1, 3, 5, 0, 0, 0); mergeInto(a, 3, intArrayOf(2, 4, 6), 3)
        check(a.contentEquals(intArrayOf(1, 2, 3, 4, 5, 6)))
    }
    case("merge bounded concatenation-sort oracle") {
        val samples = arrays(intArrayOf(-1, 0, 1), 3)
        for (x in samples) for (y in samples) {
            val a = x.sortedArray().copyOf(x.size + y.size)
            val b = y.sortedArray(); mergeInto(a, x.size, b, y.size)
            check(a.contentEquals((x + y).sortedArray()))
        }
    }
    case("merge empty and destination suffix") {
        val a = intArrayOf(1, 3, 0, 99); mergeInto(a, 2, intArrayOf(2), 1)
        check(a.contentEquals(intArrayOf(1, 2, 3, 99)))
        mergeInto(intArrayOf(), 0, intArrayOf(), 0)
    }
    case("merge alias refused before mutation") {
        val a = intArrayOf(1, 2, 0, 0); refused { mergeInto(a, 2, a, 2) }; check(a[2] == 0)
    }
    case("merge capacity refused before mutation") {
        val a = intArrayOf(1); refused { mergeInto(a, 1, intArrayOf(2), 1) }; check(a[0] == 1)
    }
    case("merge unsorted prefix refused") { refused { mergeInto(intArrayOf(2, 1, 0), 2, intArrayOf(3), 1) } }
    case("merge negative size refused") { refused { mergeInto(intArrayOf(), -1, intArrayOf(), 0) } }
    case("fixed window corrected maximum") { check(maxFixedSum(intArrayOf(1,4,2,10,2,3,1,0,20), 4) == 24L) }
    case("fixed window negative and widened delta") {
        check(maxFixedSum(intArrayOf(-5, -2, -7), 2) == -7L)
        check(maxFixedSum(intArrayOf(Int.MIN_VALUE, Int.MAX_VALUE), 1) == Int.MAX_VALUE.toLong())
        check(maxFixedSum(intArrayOf(Int.MAX_VALUE, Int.MAX_VALUE), 2) == 4294967294L)
    }
    case("fixed window bounded direct sum oracle") {
        for (a in arrays(intArrayOf(-2,0,3), 5)) for (width in 1..a.size) {
            val expected = (0..a.size-width).maxOf { a.sliceArray(it until it+width).sumOf { v -> v.toLong() } }
            check(maxFixedSum(a, width) == expected)
        }
    }
    case("fixed window zero refused") { refused { maxFixedSum(intArrayOf(1), 0) } }
    case("fixed window too large refused") { refused { maxFixedSum(intArrayOf(1), 2) } }
    case("fixed window empty refused") { refused { maxFixedSum(intArrayOf(), 1) } }
    case("minimum window worked length") { check(minLengthAtLeast(intArrayOf(2,3,1,2,4,3), 7) == 2) }
    case("minimum window empty absent zeros") {
        check(minLengthAtLeast(intArrayOf(), 1) == 0 && minLengthAtLeast(intArrayOf(0,0), 1) == 0)
        check(minLengthAtLeast(intArrayOf(0,0,5), 5) == 1)
    }
    case("minimum window large target") { check(minLengthAtLeast(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE), 4294967294L) == 2) }
    case("minimum window bounded exhaustive oracle") {
        for (a in arrays(intArrayOf(0,1,3), 5)) for (target in 1L..8L)
            check(minLengthAtLeast(a, target) == shortestReference(a, target))
    }
    case("minimum window negatives refused") { refused { minLengthAtLeast(intArrayOf(4,-3,2), 3) } }
    case("minimum window nonpositive target refused") { refused { minLengthAtLeast(intArrayOf(1), 0) } }
    case("swap same index preserves value") { val a = intArrayOf(7); swap(a,0,0); check(a[0] == 7) }
    case("swap invalid index refused before mutation") { val a=intArrayOf(7); refused { swap(a,0,1) }; check(a[0]==7) }
    case("reverse full partial and empty") {
        val a=intArrayOf(1,2,3,4); reverseRange(a,1,3); check(a.contentEquals(intArrayOf(1,3,2,4)))
        reverseRange(a,0,4); check(a.contentEquals(intArrayOf(4,2,3,1))); reverseRange(intArrayOf(),0,0)
    }
    case("reverse invalid interval refused") { refused { reverseRange(intArrayOf(1),1,0) } }
    case("rotation worked example") { val a=IntArray(7){it+1}; rotateRight(a,3); check(a.contentEquals(intArrayOf(5,6,7,1,2,3,4))) }
    case("rotation empty accepts every signed distance") { rotateRight(intArrayOf(),Int.MIN_VALUE); rotateRight(intArrayOf(),0) }
    case("rotation bounded modular-position oracle") {
        for (n in 1..12) for (k in listOf(Int.MIN_VALUE,-25,-1,0,1,25,Int.MAX_VALUE)) {
            val a=IntArray(n){it}; rotateRight(a,k)
            val expected=IntArray(n); for(i in 0 until n) expected[Math.floorMod(i.toLong()+k,n.toLong()).toInt()]=i
            check(a.contentEquals(expected))
        }
    }
    case("Dutch flag worked example") { val a=intArrayOf(2,0,2,1,1,0); sortThree(a); check(a.contentEquals(intArrayOf(0,0,1,1,2,2))) }
    case("Dutch flag exhaustive small sort oracle") {
        for (raw in arrays(intArrayOf(0,1,2),6)) { val a=raw.copyOf(); sortThree(a); check(a.contentEquals(raw.sortedArray())) }
    }
    case("Dutch flag invalid value refused before mutation") {
        val a=intArrayOf(2,0,7); refused { sortThree(a) }; check(a.contentEquals(intArrayOf(2,0,7)))
    }
    case("prefix worked half-open sum") { check(PrefixTotals(intArrayOf(1,2,3,4,5)).sum(1,4)==9L) }
    case("prefix empty range and empty input") { check(PrefixTotals(intArrayOf()).sum(0,0)==0L) }
    case("prefix widened sum") { check(PrefixTotals(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE)).sum(0,2)==4294967294L) }
    case("prefix source mutation snapshot") { val a=intArrayOf(1,2); val p=PrefixTotals(a); a[0]=9; check(p.sum(0,2)==3L) }
    case("prefix bounded all-range oracle") {
        for(a in arrays(intArrayOf(-2,0,3),5)) { val p=PrefixTotals(a)
            for(l in 0..a.size)for(r in l..a.size) check(p.sum(l,r)==a.sliceArray(l until r).sumOf{it.toLong()})
        }
    }
    case("prefix invalid endpoint refused") { refused { PrefixTotals(intArrayOf(1)).sum(0,2) } }
    case("subarray repeated prefix multiplicity") { check(countTargetSubarrays(intArrayOf(0,0,0),0)==6L) }
    case("subarray signed values and no empty answer") { check(countTargetSubarrays(intArrayOf(1,-1,1),1)==3L && countTargetSubarrays(intArrayOf(),0)==0L) }
    case("subarray bounded direct interval oracle") {
        for(a in arrays(intArrayOf(-1,0,1),6))for(target in -3..3)check(countTargetSubarrays(a,target)==countReference(a,target))
    }
    case("subarray result exceeds Int") { check(countTargetSubarrays(IntArray(100000),0)==5000050000L) }
    case("search empty pattern at zero") { check(kmpSearchUnits("","")==0 && kmpSearchUnits("abc","")==0 && naiveSearchUnits("abc","")==0) }
    case("search absent and too-long pattern") { check(kmpSearchUnits("abc","abcd")==-1 && naiveSearchUnits("abc","abcd")==-1) }
    case("KMP prefix-function worked borders") { check(prefixFunction("ababaca").contentEquals(intArrayOf(0,0,1,2,3,0,1))) }
    case("KMP fallback and first offset") { check(kmpSearchUnits("abababaca","ababaca")==2) }
    case("search UTF16 offset declared") { check(kmpSearchUnits("😀a","a")==2 && naiveSearchUnits("😀a","a")==2) }
    case("search bounded JVM indexOf oracle") {
        val samples=strings(listOf("a","b","😀"),4)
        for(text in samples)for(pattern in samples) { val expected=text.indexOf(pattern)
            check(kmpSearchUnits(text,pattern)==expected && naiveSearchUnits(text,pattern)==expected)
        }
    }
    case("prefix function bounded proper-border oracle") {
        for(s in strings(listOf("a","b"),7)) {
            val table=prefixFunction(s)
            for(i in s.indices) {
                val expected=(0..i).filter{length->s.take(length)==s.substring(i+1-length,i+1)}.max()
                check(table[i]==expected)
            }
        }
    }
    case("anagram lowercase true and false") { check(anagramLowercase("anagram","nagaram") && !anagramLowercase("rat","car")) }
    case("anagram empty and unequal size") { check(anagramLowercase("","") && !anagramLowercase("a","")) }
    case("anagram alphabet validated even with unequal size") { refused { anagramLowercase("A","") } }
    case("anagram codepoints supplementary and combining") {
        check(anagramCodePoints("😀a","a😀")); check(!anagramCodePoints("é","e\u0301"))
        check(anagramCodePoints("e\u0301","\u0301e"))
    }
    case("anagram bounded sorted-codepoint oracle") {
        val samples=strings(listOf("a","b","😀"),3)
        for(a in samples)for(b in samples)check(anagramCodePoints(a,b)==a.codePoints().toArray().sortedArray().contentEquals(b.codePoints().toArray().sortedArray()))
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
