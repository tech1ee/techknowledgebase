package stacksqueues

private fun arrays(alphabet: IntArray, maxLength: Int): List<IntArray> {
    val result = mutableListOf(IntArray(0)); var level = listOf(IntArray(0))
    repeat(maxLength) { level = level.flatMap { prefix -> alphabet.map { prefix + it } }; result.addAll(level) }
    return result
}

private fun rectangleReference(heights: IntArray): Long {
    var best = 0L
    for (left in heights.indices) {
        var height = Int.MAX_VALUE
        for (right in left until heights.size) {
            height = minOf(height, heights[right])
            best = maxOf(best, height.toLong() * (right - left + 1L))
        }
    }
    return best
}

fun main() {
    val names = mutableListOf<String>()
    fun case(name: String, body: () -> Unit) { check(name !in names); body(); names.add(name) }
    fun empty(body: () -> Unit) { check(runCatching(body).exceptionOrNull() is NoSuchElementException) }
    fun invalid(body: () -> Unit) { check(runCatching(body).exceptionOrNull() is IllegalArgumentException) }
    case("Kotlin deque LIFO order") { val a=ArrayDeque<Int>(); listOf(1,2,3).forEach(a::addLast); check(listOf(a.removeLast(),a.removeLast(),a.removeLast())==listOf(3,2,1)) }
    case("Kotlin deque FIFO order") { val a=ArrayDeque<Int>(); listOf(1,2,3).forEach(a::addLast); check(listOf(a.removeFirst(),a.removeFirst(),a.removeFirst())==listOf(1,2,3)) }
    case("Kotlin nullable removal versus empty sentinel") { val a=ArrayDeque<Int?>(); a.addLast(null); check(a.removeFirst()==null && a.isEmpty()); check(a.removeFirstOrNull()==null) }
    case("Kotlin empty throwing removal") { empty { ArrayDeque<Int>().removeFirst() } }
    case("brackets nested and sequential") { check(balancedBrackets("{[]}") && balancedBrackets("()[]{}")) }
    case("brackets crossing and unmatched") { check(!balancedBrackets("([)]") && !balancedBrackets("]") && !balancedBrackets("((")) }
    case("brackets strict versus filter policy") { check(!balancedBrackets("x(y)") && balancedBrackets("x(y)",true) && balancedBrackets("")) }
    case("bracket bounded independent reduction oracle") {
        var level = listOf(""); val samples=mutableListOf("")
        repeat(5) { level=level.flatMap { prefix->listOf('(',')','[',']').map{prefix+it} }; samples.addAll(level) }
        for(text in samples) {
            var reduced=text
            while(true) { val next=reduced.replace("()","").replace("[]",""); if(next==reduced)break; reduced=next }
            check(balancedBrackets(text)==reduced.isEmpty())
        }
    }
    case("minimum stack worked values") { val a=MinStack(); listOf(5,3,7,2).forEach(a::push); check(a.minimum()==2 && a.pop()==2 && a.minimum()==3 && a.top()==7) }
    case("minimum stack repeated minima") { val a=MinStack(); listOf(2,1,1).forEach(a::push); check(a.pop()==1 && a.minimum()==1 && a.pop()==1 && a.minimum()==2) }
    case("minimum stack integer extremes") { val a=MinStack(); a.push(Int.MAX_VALUE); a.push(Int.MIN_VALUE); check(a.minimum()==Int.MIN_VALUE && a.pop()==Int.MIN_VALUE && a.minimum()==Int.MAX_VALUE) }
    case("minimum stack empty operations") { val a=MinStack(); empty{a.pop()}; empty{a.top()}; empty{a.minimum()}; check(a.size==0) }
    case("minimum stack bounded sequence oracle") {
        for(code0 in 0 until 4096) {
            var code=code0; val a=MinStack(); val expected=mutableListOf<Int>()
            repeat(6) {
                when(val operation=code%4) {
                    0,1,2 -> { val value=operation-1; a.push(value); expected.add(value) }
                    else -> if(expected.isEmpty())empty{a.pop()} else check(a.pop()==expected.removeAt(expected.lastIndex))
                }
                code/=4; check(a.size==expected.size)
                if(expected.isNotEmpty())check(a.minimum()==expected.min() && a.top()==expected.last())
            }
        }
    }
    case("two stack queue worked order") { val a=TwoStackQueue<Int>(); listOf(1,2,3).forEach(a::add); check(a.peek()==1 && a.remove()==1); a.add(4); check(a.snapshot()==listOf(2,3,4)) }
    case("two stack queue no early transfer") { val a=TwoStackQueue<Int>(); listOf(1,2,3).forEach(a::add); a.peek(); a.add(4); check(a.movedElements==3L && a.peek()==1 && a.movedElements==3L) }
    case("two stack queue moves each element once") { val a=TwoStackQueue<Int>(); repeat(20){a.add(it)}; repeat(10){check(a.remove()==it)}; repeat(10){a.add(20+it)}; val rest=(10 until 30).map{a.remove()}; check(rest==(10 until 30).toList() && a.movedElements==30L) }
    case("two stack queue nullable data") { val a=TwoStackQueue<Int?>(); a.add(null); check(a.peek()==null && a.remove()==null && a.size==0) }
    case("two stack queue empty operations") { val a=TwoStackQueue<Int>(); empty{a.remove()}; empty{a.peek()} }
    case("two stack queue bounded list oracle") {
        for(code0 in 0 until 2187) {
            var code=code0; val a=TwoStackQueue<Int>(); val expected=mutableListOf<Int>(); var added=0L
            repeat(7) { step ->
                when(code%3) {
                    0 -> { a.add(step); expected.add(step); added++ }
                    1 -> if(expected.isEmpty())empty{a.remove()}else check(a.remove()==expected.removeAt(0))
                    2 -> if(expected.isEmpty())empty{a.peek()}else check(a.peek()==expected.first())
                }
                code/=3; check(a.snapshot()==expected && a.size==expected.size && a.movedElements<=added)
            }
        }
    }
    case("ring capacity validation") { invalid{RingQueue<Int>(0)}; invalid{RingQueue<Int>(-1)} }
    case("ring empty refusal") { val a=RingQueue<Int>(2); empty{a.remove()}; empty{a.peek()} }
    case("ring full rejection preserves contents") { val a=RingQueue<Int>(2); check(a.offer(1) && a.offer(2) && !a.offer(3)); check(a.snapshot()==listOf(1,2) && a.size==2) }
    case("ring wraparound trace") { val a=RingQueue<Int>(3); listOf(1,2,3).forEach{check(a.offer(it))}; check(a.remove()==1); check(a.offer(4)); check(a.snapshot()==listOf(2,3,4)) }
    case("ring singleton repeated wraps") { val a=RingQueue<Int>(1); repeat(20){check(a.offer(it) && !a.offer(-1) && a.remove()==it)}; check(a.size==0) }
    case("ring null is a present entry") { val a=RingQueue<Int?>(1); check(a.offer(null) && !a.offer(1) && a.peek()==null && a.remove()==null && a.size==0) }
    case("ring bounded queue oracle") {
        for(capacity in 1..4)for(code0 in 0 until 2187) {
            var code=code0; val a=RingQueue<Int>(capacity); val expected=mutableListOf<Int>()
            repeat(7){step ->
                when(code%3) {
                    0 -> { val accepted=expected.size<capacity; check(a.offer(step)==accepted); if(accepted)expected.add(step) }
                    1 -> if(expected.isEmpty())empty{a.remove()}else check(a.remove()==expected.removeAt(0))
                    2 -> if(expected.isEmpty())empty{a.peek()}else check(a.peek()==expected.first())
                }
                code/=3; check(a.snapshot()==expected && a.size==expected.size)
            }
        }
    }
    case("next greater worked indices and derived values") { val a=intArrayOf(4,5,2,10,8); val next=nextGreaterIndices(a); check(next.contentEquals(intArrayOf(1,3,3,-1,-1))); check(next.map{if(it<0)null else a[it]}==listOf(5,10,10,null,null)) }
    case("next greater equality is not strictly greater") { check(nextGreaterIndices(intArrayOf(2,2,3)).contentEquals(intArrayOf(2,2,-1))) }
    case("next greater negative one is valid value") { check(nextGreaterIndices(intArrayOf(-2,-1)).contentEquals(intArrayOf(1,-1))) }
    case("next greater empty") { check(nextGreaterIndices(intArrayOf()).isEmpty()) }
    case("next greater exhaustive direct oracle") {
        for(a in arrays(intArrayOf(-1,0,1),6)) {
            val expected=IntArray(a.size){i->(i+1 until a.size).firstOrNull{a[it]>a[i]}?:-1}
            check(nextGreaterIndices(a).contentEquals(expected))
        }
    }
    case("daily temperature worked distances") { check(dailyTemperatures(intArrayOf(73,74,75,71,69,72,76,73)).contentEquals(intArrayOf(1,1,4,2,1,1,0,0))) }
    case("daily temperatures equal and descending") { check(dailyTemperatures(intArrayOf(3,3,2,1)).contentEquals(IntArray(4))) }
    case("daily temperatures exhaustive direct oracle") {
        for(a in arrays(intArrayOf(1,2,3),6)) {
            val expected=IntArray(a.size){i->val next=(i+1 until a.size).firstOrNull{a[it]>a[i]}; if(next==null)0 else next-i}
            check(dailyTemperatures(a).contentEquals(expected))
        }
    }
    case("histogram worked maximum") { check(largestRectangle(intArrayOf(2,1,5,6,2,3))==10L) }
    case("histogram empty zero and equal bars") { check(largestRectangle(intArrayOf())==0L && largestRectangle(intArrayOf(0,0))==0L && largestRectangle(intArrayOf(2,2,2))==6L) }
    case("histogram final flush is required") { check(largestRectangle(intArrayOf(1,2,3))==4L) }
    case("histogram area widened before multiply") { check(largestRectangle(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE))==4294967294L) }
    case("histogram negatives refused") { invalid{largestRectangle(intArrayOf(1,-1))} }
    case("histogram exhaustive interval oracle") { for(a in arrays(intArrayOf(0,1,3),6))check(largestRectangle(a)==rectangleReference(a)) }
    case("sliding maximum worked output") { check(slidingMaximum(intArrayOf(1,3,-1,-3,5,3,6,7),3).contentEquals(intArrayOf(3,3,5,5,6,7))) }
    case("sliding maximum equal and negative") { check(slidingMaximum(intArrayOf(-2,-2,-3),2).contentEquals(intArrayOf(-2,-2))) }
    case("sliding maximum every valid width oracle") { for(a in arrays(intArrayOf(-1,0,1),5))for(width in 1..a.size){val expected=IntArray(a.size-width+1){a.sliceArray(it until it+width).max()};check(slidingMaximum(a,width).contentEquals(expected))} }
    case("sliding maximum invalid widths") { invalid{slidingMaximum(intArrayOf(1),0)}; invalid{slidingMaximum(intArrayOf(),1)}; invalid{slidingMaximum(intArrayOf(1),2)} }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
