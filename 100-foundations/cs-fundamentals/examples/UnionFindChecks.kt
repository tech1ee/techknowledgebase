package unionfindpatterns

private fun rejects(block:()->Unit):Boolean=try {block();false}catch(_:IllegalArgumentException){true}
private fun flood(grid:Array<CharArray>):Int {
    val land=mutableSetOf<Pair<Int,Int>>()
    for(r in grid.indices)for(c in grid[r].indices)if(grid[r][c]=='1')land.add(r to c)
    var count=0
    while(land.isNotEmpty()) {
        val q=ArrayDeque<Pair<Int,Int>>();val start=land.first();land.remove(start);q.add(start);count++
        while(q.isNotEmpty()) {
            val(r,c)=q.removeFirst()
            for(cell in listOf(r-1 to c,r+1 to c,r to c-1,r to c+1))if(land.remove(cell))q.add(cell)
        }
    }
    return count
}
fun main() {
    val names=mutableListOf<String>()
    fun verify(name:String,value:Boolean) {check(value){name};names.add(name)}
    verify("empty",UnionFind(0).count==0)
    verify("negative size",rejects{UnionFind(-1)})
    val single=UnionFind(1)
    verify("singleton reflexive",single.connected(0,0)&&single.componentSize(0)==1)
    verify("singleton no merge",!single.union(0,0)&&single.count==1)
    val uf=UnionFind(5)
    verify("three successful merges",uf.union(0,1)&&uf.union(2,3)&&uf.union(1,3))
    verify("parent trace",uf.parents()==listOf(0,0,0,2,4))
    verify("root rank",uf.ranks()==listOf(2,0,1,0,0))
    verify("distinct parents connected",uf.parents()[1]!=uf.parents()[3]&&uf.connected(1,3))
    verify("full visited compression",uf.parents()==listOf(0,0,0,0,4))
    verify("rank is historical",uf.ranks()[0]==2&&uf.componentSize(3)==4)
    verify("repeated merge count",!uf.union(0,3)&&uf.count==2)
    val before=uf.parents()
    verify("invalid endpoint before write",rejects{uf.union(4,5)}&&uf.parents()==before)
    verify("negative endpoint",rejects{uf.find(-1)})
    val branch=UnionFind(8)
    for(e in listOf(0 to 1,2 to 3,4 to 5,6 to 7,0 to 2,4 to 6,0 to 4))branch.union(e.first,e.second)
    branch.find(7)
    verify("unvisited branches unchanged",branch.parents()==listOf(0,0,0,2,0,4,0,0))
    verify("static islands",numIslands(arrayOf("110".toCharArray(),"010".toCharArray(),"001".toCharArray()))==2)
    verify("diagonals separate",numIslands(arrayOf("10".toCharArray(),"01".toCharArray()))==2)
    verify("zero columns",numIslands(arrayOf(charArrayOf(),charArrayOf()))==0)
    verify("ragged empty first row",rejects{numIslands(arrayOf(charArrayOf(),charArrayOf('1')))})
    verify("invalid cell",rejects{numIslands(arrayOf(charArrayOf('x')))})
    var grids=true
    for(mask in 0 until 64) {
        val grid=Array(2){r->CharArray(3){c->if(mask and(1 shl(r*3+c))==0)'0'else'1'}}
        val saved=grid.map{String(it)}
        if(numIslands(grid)!=flood(grid)||grid.map{String(it)}!=saved)grids=false
    }
    verify("all two by three grids readonly",grids)
    verify("closing edge",findRedundantConnection(3,listOf(0 to 1,0 to 2,1 to 2))==(1 to 2))
    verify("parallel edge",findRedundantConnection(6,listOf(4 to 5,5 to 4))==(5 to 4))
    verify("self loop",findRedundantConnection(1,listOf(0 to 0))==(0 to 0))
    verify("valid empty forest",findRedundantConnection(0,emptyList())==null)
    verify("declared isolated vertices",findRedundantConnection(5,listOf(1 to 4))==null)
    verify("validate all edges before early reject",rejects{findRedundantConnection(2,listOf(0 to 0,0 to 2))})
    println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
