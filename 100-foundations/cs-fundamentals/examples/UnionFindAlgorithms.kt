package unionfindpatterns

class UnionFind(n:Int) {
    init { require(n>=0) { "nonnegative size required" } }
    private val parent=IntArray(n){it}
    private val rank=IntArray(n)
    private val sizes=IntArray(n){1}
    var count=n
        private set
    private fun vertex(x:Int) { require(x in parent.indices) { "invalid vertex" } }
    fun find(x:Int):Int {
        vertex(x)
        var root=x
        while(parent[root]!=root) root=parent[root]
        var node=x
        while(node!=root) {
            val next=parent[node]
            parent[node]=root
            node=next
        }
        return root
    }
    fun union(x:Int,y:Int):Boolean {
        vertex(x);vertex(y)
        var a=find(x);var b=find(y)
        if(a==b)return false
        if(rank[a]<rank[b]) {val t=a;a=b;b=t}
        parent[b]=a
        sizes[a]+=sizes[b]
        if(rank[a]==rank[b])rank[a]++
        count--
        return true
    }
    fun connected(x:Int,y:Int):Boolean { vertex(x);vertex(y);return find(x)==find(y) }
    fun componentSize(x:Int):Int=sizes[find(x)]
    fun parents():List<Int> = parent.toList()
    fun ranks():List<Int> = rank.toList()
}

fun numIslands(grid:Array<CharArray>):Int {
    val rows=grid.size;val cols=grid.firstOrNull()?.size?:0
    require(grid.all{row->row.size==cols&&row.all{it=='0'||it=='1'}}) { "rectangular binary grid required" }
    val uf=UnionFind(Math.multiplyExact(rows,cols))
    var water=0
    for(r in 0 until rows)for(c in 0 until cols) {
        if(grid[r][c]=='0') {water++;continue}
        if(r+1<rows&&grid[r+1][c]=='1')uf.union(r*cols+c,(r+1)*cols+c)
        if(c+1<cols&&grid[r][c+1]=='1')uf.union(r*cols+c,r*cols+c+1)
    }
    return uf.count-water
}

fun findRedundantConnection(n:Int,edges:List<Pair<Int,Int>>):Pair<Int,Int>? {
    require(n>=0&&edges.all{(u,v)->u in 0 until n&&v in 0 until n}) { "declared zero-based endpoints required" }
    val uf=UnionFind(n)
    return edges.firstOrNull{(u,v)->!uf.union(u,v)}
}
