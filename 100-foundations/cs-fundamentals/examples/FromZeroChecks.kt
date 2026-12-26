package fromzero

import kotlin.random.Random

private inline fun <reified T : Throwable> refuses(block: () -> Unit) {
    val failure = runCatching(block).exceptionOrNull()
    check(failure is T) { "Expected ${T::class.simpleName}, got $failure" }
}

private fun wrappingIncrement(value: Int): Int = value + 1

fun main() {
    val names = mutableListOf<String>()
    fun verify(name: String, block: () -> Unit) {
        check(name !in names)
        block()
        names.add(name)
    }
    verify("val_binding_allows_array_mutation") { val a = intArrayOf(1); a[0] = 2; check(a[0] == 2) }
    verify("integer_promotion_before_addition") { val x = Int.MAX_VALUE; check(x.toLong() + 1 == 2147483648L) }
    verify("integer_promotion_after_addition_too_late") { check(wrappingIncrement(Int.MAX_VALUE).toLong() == Int.MIN_VALUE.toLong()) }
    verify("division_and_remainder") { val x = 7; check(x / 2 == 3 && x % 2 == 1) }
    verify("utf16_supplementary_character_two_units") { check("\uD83D\uDE00".length == 2) }
    verify("empty_array_indices") { check(IntArray(0).indices.isEmpty()) }
    verify("range_inclusive_and_exclusive") { check((0..3).toList() == listOf(0,1,2,3)); check((0 until 3).toList() == listOf(0,1,2)) }
    verify("checked_power_default_argument") { check(checkedPower(3) == 9L && checkedPower(3,3) == 27L) }
    verify("checked_power_zero_exponent") { check(checkedPower(0,0) == 1L) }
    verify("checked_power_negative_refused") { refuses<IllegalArgumentException> { checkedPower(3,-1) } }
    verify("checked_power_overflow_refused") { refuses<ArithmeticException> { checkedPower(2,63) } }
    verify("maximum_all_negative") { check(maximum(intArrayOf(-7,-2,-9)) == -2) }
    verify("maximum_empty_refused") { refuses<IllegalArgumentException> { maximum(intArrayOf()) } }
    verify("linear_search_first_duplicate") { check(linearSearch(intArrayOf(5,2,5),5) == 0) }
    verify("linear_search_absent_and_empty") { check(linearSearch(intArrayOf(),2) == -1 && linearSearch(intArrayOf(1),2) == -1) }
    verify("binary_search_boundaries") { val a = intArrayOf(1,3,5,7); check(binarySearch(a,1) == 0 && binarySearch(a,7) == 3 && binarySearch(a,4) == -1) }
    verify("binary_search_empty") { check(binarySearch(intArrayOf(),1) == -1) }
    verify("sorting_bounded_independent_oracle") {
        val rng = Random(19)
        repeat(100) {
            val input = IntArray(rng.nextInt(21)) { rng.nextInt(-10,11) }
            val original = input.copyOf()
            val expected = input.sortedArray()
            val merged = mergeSort(input)
            check(input.contentEquals(original) && merged.contentEquals(expected) && merged !== input)
            bubbleSort(input)
            check(input.contentEquals(expected))
        }
    }
    verify("binary_search_bounded_membership_oracle") {
        val input = intArrayOf(-5,-3,-3,0,2,7,9)
        for (target in -7..11) {
            val index = binarySearch(input,target)
            check(if (target in input) index in input.indices && input[index] == target else index == -1)
        }
    }
    verify("merge_singleton_distinct_copy") { val a = intArrayOf(1); check(mergeSort(a) !== a) }
    verify("stack_lifo_and_peek") { val s = Stack<Int>(); s.push(1); s.push(2); check(s.peek()==2 && s.size==2); check(s.pop()==2 && s.pop()==1 && s.isEmpty()) }
    verify("stack_empty_refused") { refuses<NoSuchElementException> { Stack<Int>().pop() } }
    verify("queue_fifo_and_peek") { val q = Queue<Int>(); q.enqueue(1); q.enqueue(2); check(q.peek()==1 && q.size==2); check(q.dequeue()==1 && q.dequeue()==2 && q.isEmpty()) }
    verify("queue_reusable_after_empty") { val q=Queue<Int>(); q.enqueue(1); q.dequeue(); q.enqueue(2); check(q.dequeue()==2) }
    verify("queue_empty_refused") { refuses<NoSuchElementException> { Queue<Int>().dequeue() } }
    verify("balanced_brackets_nested") { check(balancedBrackets("x + {[()]}")) }
    verify("balanced_brackets_order_and_leftovers") { check(!balancedBrackets("([)]") && !balancedBrackets("(") && !balancedBrackets(")") && balancedBrackets("")) }
    verify("linked_list_order_and_tail") { val l=SinglyLinkedList<Int>(); l.addFirst(2); l.addFirst(1); l.addLast(3); check(l.toList()==listOf(1,2,3) && l.size==3 && l.contains(2) && !l.contains(4)) }
    verify("linked_list_empty_refill") { val l=SinglyLinkedList<Int>(); check(l.removeFirstOrNull()==null); l.addLast(1); check(l.removeFirstOrNull()==1 && l.size==0); l.addLast(2); check(l.toList()==listOf(2)) }
    verify("factorial_zero_and_twenty") { check(factorial(0)==1L && factorial(20)==2432902008176640000L) }
    verify("factorial_domain_refused") { refuses<IllegalArgumentException> { factorial(-1) }; refuses<IllegalArgumentException> { factorial(21) } }
    verify("fibonacci_forms_agree_small") { for (n in 0..20) check(fibonacciNaive(n)==fibonacciMemo(n) && fibonacciMemo(n)==fibonacciTable(n) && fibonacciTable(n)==fibonacciConstantSpace(n)) }
    verify("fibonacci_maximum_long_index") { check(fibonacciMemo(92)==7540113804746346429L && fibonacciTable(92)==7540113804746346429L && fibonacciConstantSpace(92)==7540113804746346429L) }
    verify("fibonacci_domains_refused") { refuses<IllegalArgumentException> { fibonacciNaive(31) }; refuses<IllegalArgumentException> { fibonacciMemo(-1) }; refuses<IllegalArgumentException> { fibonacciConstantSpace(93) } }
    verify("knapsack_worked_result") { check(knapsack(intArrayOf(1,2,3),intArrayOf(6,10,12),5)==22L) }
    verify("knapsack_zero_weight_once") { check(knapsack(intArrayOf(0,0),intArrayOf(3,4),0)==7L) }
    verify("knapsack_bruteforce_oracle") {
        val rng=Random(23)
        repeat(30) {
            val n=rng.nextInt(8); val w=IntArray(n){rng.nextInt(5)}; val v=IntArray(n){rng.nextInt(-3,16)}; val capacity=rng.nextInt(11)
            var best=0L
            for (mask in 0 until (1 shl n)) {
                var weight=0; var value=0L
                for (i in 0 until n) if ((mask and (1 shl i)) != 0) { weight+=w[i]; value+=v[i] }
                if (weight<=capacity) best=maxOf(best,value)
            }
            check(knapsack(w,v,capacity)==best)
        }
    }
    verify("knapsack_invalid_inputs") { refuses<IllegalArgumentException> { knapsack(intArrayOf(1),intArrayOf(),1) }; refuses<IllegalArgumentException> { knapsack(intArrayOf(-1),intArrayOf(2),1) } }
    val edges=listOf(0 to 1,0 to 2,1 to 3,2 to 3)
    val graph=undirectedGraph(5,edges)
    verify("graph_representations_agree") { val m=adjacencyMatrix(5,edges); for (u in graph.indices) for (v in graph.indices) check((v in graph[u])==(m[u][v]==1)) }
    verify("graph_bad_vertex_refused") { refuses<IllegalArgumentException> { undirectedGraph(2,listOf(0 to 2)) } }
    verify("dfs_recursive_and_frames_same_neighbor_order") { check(dfsRecursive(graph,0)==dfsIterative(graph,0)); check(dfsIterative(graph,0)==listOf(0,1,3,2)) }
    verify("bfs_layer_order") { check(bfs(graph,0)==listOf(0,1,2,3)) }
    verify("bfs_selfloop_duplicate_edges_once") { check(bfs(undirectedGraph(2,listOf(0 to 0,0 to 1,0 to 1)),0)==listOf(0,1)) }
    verify("traversals_reject_invalid_start") { refuses<IllegalArgumentException> { bfs(emptyArray<List<Int>>(),0) } }
    verify("shortest_path_reconstruction") { check(shortestUnweightedPath(graph,0,3)==listOf(0,1,3)) }
    verify("shortest_path_unreachable") { check(shortestUnweightedPath(graph,0,4).isEmpty()) }
    verify("shortest_path_same_vertex") { check(shortestUnweightedPath(graph,0,0)==listOf(0)) }
    verify("dijkstra_over_int_range") { val g=listOf(listOf(WeightedEdge(1,2_000_000_000)),listOf(WeightedEdge(2,2_000_000_000)),emptyList()); check(dijkstra(g,0)[2]==4_000_000_000L) }
    verify("dijkstra_unreachable_sentinel") { check(dijkstra(listOf(emptyList(),emptyList()),0)[1]==Long.MAX_VALUE) }
    verify("dijkstra_negative_weight_refused") { refuses<IllegalArgumentException> { dijkstra(listOf(listOf(WeightedEdge(0,-1))),0) } }
    verify("dijkstra_floyd_warshall_oracle") {
        val rng=Random(31)
        repeat(30) {
            val n=5; val g=List(n){mutableListOf<WeightedEdge>()}; val d=Array(n){LongArray(n){Long.MAX_VALUE}}
            for (i in 0 until n) d[i][i]=0
            repeat(18) { val a=rng.nextInt(n); val b=rng.nextInt(n); val weight=rng.nextInt(10); g[a].add(WeightedEdge(b,weight)); d[a][b]=minOf(d[a][b],weight.toLong()) }
            for (k in 0 until n) for (i in 0 until n) for (j in 0 until n) if (d[i][k]!=Long.MAX_VALUE && d[k][j]!=Long.MAX_VALUE) d[i][j]=minOf(d[i][j],d[i][k]+d[k][j])
            for (start in 0 until n) check(dijkstra(g,start).contentEquals(d[start]))
        }
    }
    verify("segment_tree_empty_and_empty_interval") { check(SegmentTree(intArrayOf()).query(0,0)==0L); check(SegmentTree(intArrayOf(1)).query(1,1)==0L) }
    verify("segment_tree_update_snapshot_and_long_sum") { val a=intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE); val tree=SegmentTree(a); a[0]=0; check(tree.query(0,2)==4294967294L); tree.update(0,-1); check(tree.query(0,2)==2147483646L) }
    verify("segment_tree_adverse_indices_refused") { val tree=SegmentTree(intArrayOf(1,2)); refuses<IllegalArgumentException>{tree.update(2,9)}; refuses<IllegalArgumentException>{tree.query(-1,2)} }
    verify("segment_tree_update_range_oracle") {
        val worked = SegmentTree(intArrayOf(3,1,4,1)); check(worked.query(0,4)==9L); worked.update(2,10); check(worked.query(0,4)==15L)
        val rng=Random(37); val a=IntArray(7){rng.nextInt(-10,11)}; val tree=SegmentTree(a)
        repeat(30) {
            val position=rng.nextInt(a.size); val value=rng.nextInt(-10,11); a[position]=value; tree.update(position,value)
            for (left in 0..a.size) for (right in left..a.size) { var sum=0L; for (i in left until right) sum+=a[i]; check(tree.query(left,right)==sum) }
        }
    }
    verify("dsu_initial_and_duplicate_union") { val d=DisjointSets(3); check(d.components==3 && d.union(0,1) && !d.union(1,0) && d.connected(0,1) && d.components==2 && !d.connected(0,2)) }
    verify("dsu_empty_and_invalid_index") { check(DisjointSets(0).components==0); refuses<IllegalArgumentException>{DisjointSets(0).find(0)} }
    verify("dsu_independent_set_partition_oracle") {
        val rng=Random(41); val d=DisjointSets(6); val sets=(0 until 6).map{mutableSetOf(it)}.toMutableList()
        repeat(40) {
            val a=rng.nextInt(6); val b=rng.nextInt(6); val first=sets.first{a in it}; val second=sets.first{b in it}; val separate=first!==second
            check(d.union(a,b)==separate)
            if (separate) { first.addAll(second); sets.remove(second) }
            check(d.components==sets.size)
            for (x in 0 until 6) for (y in 0 until 6) check(d.connected(x,y)==sets.any{x in it && y in it})
        }
    }
    verify("two_sum_long_before_addition") { check(twoSumSorted(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE),4294967294L)==(0 to 1)) }
    verify("two_sum_absent_and_unsorted") { check(twoSumSorted(intArrayOf(1),2)==null); refuses<IllegalArgumentException>{twoSumSorted(intArrayOf(2,1),3)} }
    verify("fixed_window_negative_result") { check(maximumFixedWindowSum(intArrayOf(-5,-2,-3),2)==-5L) }
    verify("fixed_window_bad_width_refused") { refuses<IllegalArgumentException>{maximumFixedWindowSum(intArrayOf(1),0)}; refuses<IllegalArgumentException>{maximumFixedWindowSum(intArrayOf(),1)} }
    verify("variable_window_positive_contract") { check(minimumPositiveSumLength(intArrayOf(2,3,1,2,4,3),7)==2); check(minimumPositiveSumLength(intArrayOf(0,0),1)==0) }
    verify("variable_window_invalid_assumptions_refused") { refuses<IllegalArgumentException>{minimumPositiveSumLength(intArrayOf(4,-3,2),3)}; refuses<IllegalArgumentException>{minimumPositiveSumLength(intArrayOf(1),0)} }
    verify("prefix_half_open_and_long") { val p=prefixSums(intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE)); check(rangeSum(p,0,2)==4294967294L && rangeSum(p,1,1)==0L) }
    verify("prefix_empty_and_bad_bounds") { check(rangeSum(prefixSums(intArrayOf()),0,0)==0L); refuses<IllegalArgumentException>{rangeSum(prefixSums(intArrayOf(1)),0,2)} }
    verify("prefix_2d_empty_and_ragged") { check(rectangleSum(prefixSums2D(emptyArray()),0,0,0,0)==0L); refuses<IllegalArgumentException>{prefixSums2D(arrayOf(intArrayOf(1),intArrayOf()))} }
    verify("prefix_2d_all_rectangles_oracle") {
        val a=arrayOf(intArrayOf(1,-2,3),intArrayOf(4,5,-6)); val p=prefixSums2D(a)
        for (top in 0..2) for (bottom in top..2) for (left in 0..3) for (right in left..3) { var total=0L; for (r in top until bottom) for (c in left until right) total+=a[r][c]; check(rectangleSum(p,top,left,bottom,right)==total) }
    }
    println("{\"named_Kotlin_checks\":${names.size},\"names\":[${names.joinToString(",") { "\"$it\"" }}]}")
}
