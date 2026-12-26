package stringindexstudy

data class Match(val end:Long,val patternId:Int,val start:Long)
class AhoCorasick(patterns:List<String>){
    private val patterns=patterns.toList()
    private val alphabet:Map<Char,Int>
    private val go:List<IntArray>
    private val output:List<List<Int>>
    private val exit:IntArray
    val nodeCount:Int get()=go.size
    val alphabetSize:Int get()=alphabet.size
    val transitionSlots:Long get()=nodeCount.toLong()*alphabetSize
    val outputEntries:Int get()=output.sumOf{it.size}
    init {
        alphabet=this.patterns.flatMap{it.toList()}.toSortedSet().withIndex().associate{it.value to it.index}
        val rows=mutableListOf(IntArray(alphabet.size){-1});val outputs=mutableListOf(mutableListOf<Int>())
        for((pid,p)in this.patterns.withIndex()){
            var u=0
            for(c in p){val a=alphabet.getValue(c);if(rows[u][a]<0){rows[u][a]=rows.size;rows.add(IntArray(alphabet.size){-1});outputs.add(mutableListOf())};u=rows[u][a]}
            outputs[u].add(pid)
        }
        val fail=IntArray(rows.size);exit=IntArray(rows.size){-1};val queue=ArrayDeque<Int>()
        for(a in alphabet.values){val v=rows[0][a];if(v<0)rows[0][a]=0 else{queue.addLast(v);if(outputs[0].isNotEmpty())exit[v]=0}}
        while(queue.isNotEmpty()){
            val u=queue.removeFirst()
            for(a in alphabet.values){val v=rows[u][a]
                if(v<0)rows[u][a]=rows[fail[u]][a]
                else{fail[v]=rows[fail[u]][a];val f=fail[v];exit[v]=if(outputs[f].isNotEmpty())f else exit[f];queue.addLast(v)}
            }
        }
        go=rows.map{it.copyOf()};output=outputs.map{it.toList()}
    }
    fun matcher()=Matcher(this)
    fun search(text:String)=matcher().feed(text)
    class Matcher(private val index:AhoCorasick){
        private var state=0;private var started=false
        var offset=0L;private set
        fun feed(chunk:String):List<Match>{
            val result=mutableListOf<Match>()
            if(!started){for(pid in index.output[0])result.add(Match(0,pid,0));started=true}
            for(c in chunk){
                val a=index.alphabet[c];state=if(a==null)0 else index.go[state][a];offset=Math.addExact(offset,1)
                var u=state
                while(u>=0){for(pid in index.output[u])result.add(Match(offset,pid,offset-index.patterns[pid].length));u=index.exit[u]}
            }
            return result
        }
    }
}
data class Palindromes(val odd:IntArray,val even:IntArray,val start:Int,val length:Int,val count:Long)
fun manacher(text:String):Palindromes {
    val n=text.length;val odd=IntArray(n);val even=IntArray(n);var left=0;var right=-1
    for(i in 0 until n){
        var radius=if(i>right)1 else minOf(odd[(left.toLong()+right-i).toInt()],right-i+1)
        while(i-radius>=0 && i+radius<n && text[i-radius]==text[i+radius])radius++
        odd[i]=radius;if(i+radius-1>right){left=i-radius+1;right=i+radius-1}
    }
    left=0;right=-1
    for(i in 0 until n){
        var radius=if(i>right)0 else minOf(even[(left.toLong()+right-i+1).toInt()],right-i+1)
        while(i-radius-1>=0 && i+radius<n && text[i-radius-1]==text[i+radius])radius++
        even[i]=radius;if(i+radius-1>right){left=i-radius;right=i+radius-1}
    }
    var start=0;var length=0;var count=0L
    for(i in 0 until n){
        val candidates=listOf(i-odd[i]+1 to (2L*odd[i]-1).toInt(),i-even[i] to 2*even[i])
        for((s,len)in candidates)if(len>length || len==length && s<start){start=s;length=len}
        count+=odd[i].toLong()+even[i]
    }
    return Palindromes(odd,even,start,length,count)
}
