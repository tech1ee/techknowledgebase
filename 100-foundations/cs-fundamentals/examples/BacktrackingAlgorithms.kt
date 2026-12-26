package backtrackstudy

import java.math.BigInteger

fun subsets(input: List<Int>): List<List<Int>> {
    val values=input.toList();require(values.toSet().size==values.size)
    val answers=mutableListOf<List<Int>>();val path=mutableListOf<Int>()
    fun search(start: Int) {
        answers.add(path.toList())
        for(i in start until values.size) {
            path.add(values[i])
            try { search(i+1) }finally { path.removeAt(path.lastIndex) }
        }
    }
    search(0);return answers
}
fun permutations(input: List<Int>): List<List<Int>> {
    val values=input.toList();require(values.toSet().size==values.size)
    val answers=mutableListOf<List<Int>>();val path=mutableListOf<Int>();val used=BooleanArray(values.size)
    fun search() {
        if(path.size==values.size) { answers.add(path.toList());return }
        for(i in values.indices)if(!used[i]) {
            path.add(values[i]);used[i]=true
            try { search() }finally { used[i]=false;path.removeAt(path.lastIndex) }
        }
    }
    search();return answers
}
fun permutationsSwap(input: List<Int>): List<List<Int>> {
    val work=input.toMutableList();require(work.toSet().size==work.size)
    val answers=mutableListOf<List<Int>>()
    fun swap(a: Int,b: Int) { val old=work[a];work[a]=work[b];work[b]=old }
    fun search(start: Int) {
        if(start==work.size) { answers.add(work.toList());return }
        for(i in start until work.size) {
            swap(start,i)
            try { search(start+1) }finally { swap(start,i) }
        }
    }
    search(0);return answers
}
fun combinations(n: Int,k: Int): List<List<Int>> {
    require(n>=0 && k>=0)
    val answers=mutableListOf<List<Int>>();val path=mutableListOf<Int>()
    fun search(start: Long) {
        val needed=k-path.size
        if(needed==0) { answers.add(path.toList());return }
        for(value in start..n.toLong()-needed+1L) {
            path.add(value.toInt())
            try { search(value+1L) }finally { path.removeAt(path.lastIndex) }
        }
    }
    if(k<=n)search(1L)
    return answers
}
fun combinationSum(candidates: List<Int>,target: Int): List<List<Int>> {
    require(target>=0 && candidates.all { it>0 })
    val values=candidates.distinct().sorted();val path=mutableListOf<Int>();val answers=mutableListOf<List<Int>>()
    fun search(start: Int,remaining: Int) {
        if(remaining==0) { answers.add(path.toList());return }
        for(i in start until values.size) {
            val value=values[i]
            if(value>remaining)break
            path.add(value)
            try { search(i,remaining-value) }finally { path.removeAt(path.lastIndex) }
        }
    }
    search(0,target);return answers
}
fun uniqueSubsets(input: List<Int>): List<List<Int>> {
    val values=input.sorted();val path=mutableListOf<Int>();val answers=mutableListOf<List<Int>>()
    fun search(start: Int) {
        answers.add(path.toList())
        for(i in start until values.size) {
            if(i>start && values[i]==values[i-1])continue
            path.add(values[i])
            try { search(i+1) }finally { path.removeAt(path.lastIndex) }
        }
    }
    search(0);return answers
}
data class Queens(val boards: List<List<String>>,val calls: BigInteger,val columnTrials: BigInteger)
fun nQueens(n: Int): Queens {
    require(n>=0)
    val answers=mutableListOf<List<String>>();val path=mutableListOf<Int>()
    val columns=mutableSetOf<Int>();val down=mutableSetOf<Long>();val up=mutableSetOf<Long>()
    var calls=BigInteger.ZERO;var trials=BigInteger.ZERO
    fun search(row: Int) {
        calls+=BigInteger.ONE
        if(row==n) { answers.add(path.map { col -> ".".repeat(col)+"Q"+".".repeat(n-col-1) });return }
        for(col in 0 until n) {
            trials+=BigInteger.ONE
            val d=row.toLong()-col;val u=row.toLong()+col
            if(col in columns || d in down || u in up)continue
            columns.add(col);down.add(d);up.add(u);path.add(col)
            try { search(row+1) }finally {
                path.removeAt(path.lastIndex);columns.remove(col);down.remove(d);up.remove(u)
            }
        }
    }
    search(0);return Queens(answers,calls,trials)
}
fun solveSudoku(rows: List<String>): List<String>? {
    require(rows.size==9 && rows.all { row -> row.length==9 && row.all { it=='.' || it in '1'..'9' } })
    val board=rows.map { it.toCharArray() };val rowUsed=IntArray(9);val colUsed=IntArray(9);val boxUsed=IntArray(9)
    for(r in 0..8)for(c in 0..8)if(board[r][c]!='.') {
        val bit=1 shl (board[r][c]-'1');val box=(r/3)*3+c/3
        require((rowUsed[r] or colUsed[c] or boxUsed[box]) and bit==0) { "contradictory Sudoku givens" }
        rowUsed[r]=rowUsed[r] or bit;colUsed[c]=colUsed[c] or bit;boxUsed[box]=boxUsed[box] or bit
    }
    fun search(): List<String>? {
        var bestRow=-1;var bestCol=-1;var bestBox=-1;var bestOptions=0
        for(r in 0..8)for(c in 0..8)if(board[r][c]=='.') {
            val box=(r/3)*3+c/3
            val options=511 and (rowUsed[r] or colUsed[c] or boxUsed[box]).inv()
            if(options==0)return null
            if(bestRow<0 || Integer.bitCount(options)<Integer.bitCount(bestOptions)) {
                bestRow=r;bestCol=c;bestBox=box;bestOptions=options
            }
        }
        if(bestRow<0)return board.map { String(it) }
        val r=bestRow;val c=bestCol;val box=bestBox;var options=bestOptions
        while(options!=0) {
            val bit=options and -options;options-=bit
            board[r][c]='1'+Integer.numberOfTrailingZeros(bit)
            rowUsed[r]=rowUsed[r] or bit;colUsed[c]=colUsed[c] or bit;boxUsed[box]=boxUsed[box] or bit
            try {
                val result=search()
                if(result!=null)return result
            }finally {
                rowUsed[r]=rowUsed[r] xor bit;colUsed[c]=colUsed[c] xor bit;boxUsed[box]=boxUsed[box] xor bit
                board[r][c]='.'
            }
        }
        return null
    }
    return search()
}
fun wordExists(rows: List<String>,word: String): Boolean {
    val board=rows.map { it.codePoints().toArray() };val target=word.codePoints().toArray()
    val width=board.firstOrNull()?.size ?: 0
    require(board.all { it.size==width })
    if(target.isEmpty())return true
    if(target.size.toLong()>board.size.toLong()*width)return false
    val visited=mutableSetOf<Pair<Int,Int>>()
    fun search(r: Int,c: Int,index: Int): Boolean {
        if(r !in board.indices || c !in 0 until width || (r to c) in visited || board[r][c]!=target[index])return false
        if(index+1==target.size)return true
        visited.add(r to c)
        try { return search(r+1,c,index+1) || search(r-1,c,index+1) || search(r,c+1,index+1) || search(r,c-1,index+1) }
        finally { visited.remove(r to c) }
    }
    return board.indices.any { r -> (0 until width).any { c -> search(r,c,0) } }
}
fun parentheses(n: Int): List<String> {
    require(n>=0)
    val answers=mutableListOf<String>();val path=StringBuilder()
    fun search(opened: Int,closed: Int) {
        if(opened==n && closed==n) { answers.add(path.toString());return }
        if(opened<n) {
            path.append('(')
            try { search(opened+1,closed) }finally { path.deleteCharAt(path.lastIndex) }
        }
        if(closed<opened) {
            path.append(')')
            try { search(opened,closed+1) }finally { path.deleteCharAt(path.lastIndex) }
        }
    }
    search(0,0);return answers
}
private val phone="23456789".toList().zip(listOf("abc","def","ghi","jkl","mno","pqrs","tuv","wxyz")).toMap()
fun phoneWords(digits: String): List<String> {
    require(digits.all { it in phone })
    if(digits.isEmpty())return emptyList()
    val answers=mutableListOf<String>();val path=StringBuilder()
    fun search(index: Int) {
        if(index==digits.length) { answers.add(path.toString());return }
        for(letter in checkNotNull(phone[digits[index]])) {
            path.append(letter)
            try { search(index+1) }finally { path.deleteCharAt(path.lastIndex) }
        }
    }
    search(0);return answers
}
fun <T> estimateTree(root: T,children: (T)->List<T>,choose: (Int)->Int={ kotlin.random.Random.nextInt(it) }): BigInteger {
    var total=BigInteger.ONE;var product=BigInteger.ONE;var node=root
    while(true) {
        val options=children(node)
        if(options.isEmpty())return total
        val branch=choose(options.size);require(branch in options.indices)
        product*=BigInteger.valueOf(options.size.toLong());total+=product;node=options[branch]
    }
}
