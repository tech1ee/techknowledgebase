package segments

/** Ordered monoid fold. Values/identity are immutable; combine is pure and associative. */
class SegmentTree<T>(values:List<T>,private val identity:T,private val combine:(T,T)->T){
    val size=values.size
    private val base:Int
    private val data:MutableList<T>
    init{
        var b=1;while(b<size)b=Math.multiplyExact(b,2);base=b
        data=MutableList(Math.multiplyExact(2,base)){identity}
        for(i in values.indices)data[base+i]=values[i]
        for(i in base-1 downTo 1)data[i]=combine(data[2*i],data[2*i+1])
    }
    private fun checkRange(left:Int,right:Int){require(left>=0 && left<=right && right<=size)}
    fun set(index:Int,value:T){
        require(index in 0 until size);var i=base+index;data[i]=value;i/=2
        while(i>0){data[i]=combine(data[2*i],data[2*i+1]);i/=2}
    }
    fun prod(left:Int,right:Int):T{
        checkRange(left,right);var l=base+left;var r=base+right;var a=identity;var b=identity
        while(l<r){
            if(l%2==1){a=combine(a,data[l]);l++}
            if(r%2==1){r--;b=combine(data[r],b)}
            l/=2;r/=2
        }
        return combine(a,b)
    }
    fun all():T=data[1]
    fun validate(){
        for(i in base-1 downTo 1)check(data[i]==combine(data[2*i],data[2*i+1]))
        for(i in base+size until data.size)check(data[i]==identity)
    }
}

/** Int leaves and Int-sized length make every mathematical subrange sum fit Long. */
class SumTree(values:IntArray){
    private val tree=SegmentTree(values.map{it.toLong()},0L){a,b->a+b}
    fun set(index:Int,value:Int)=tree.set(index,value.toLong())
    fun sum(left:Int,right:Int):Long=tree.prod(left,right)
    fun validate()=tree.validate()
}

/** Affine element transforms modulo MOD, with node sums already including own tags. */
class LazyAffineSum(values:LongArray){
    companion object{const val MOD=1_000_000_007L}
    private val n=values.size
    private val capacity=Math.multiplyExact(4,maxOf(1,n))
    private val sums=LongArray(capacity)
    private val mul=LongArray(capacity){1L}
    private val add=LongArray(capacity)
    private fun norm(value:Long):Long=Math.floorMod(value,MOD)
    init{if(n>0)build(1,0,n,values)}
    private fun build(node:Int,start:Int,end:Int,values:LongArray){
        if(end-start==1){sums[node]=norm(values[start]);return}
        val mid=start+(end-start)/2;build(2*node,start,mid,values);build(2*node+1,mid,end,values);pull(node)
    }
    private fun pull(node:Int){sums[node]=(sums[2*node]+sums[2*node+1])%MOD}
    private fun applyNode(node:Int,length:Int,a:Long,b:Long){
        sums[node]=(a*sums[node]+b*(length.toLong()%MOD))%MOD
        // New transform is composed after the older pending transform.
        mul[node]=a*mul[node]%MOD;add[node]=(a*add[node]+b)%MOD
    }
    private fun push(node:Int,start:Int,end:Int){
        if(end-start>1 && (mul[node]!=1L || add[node]!=0L)){
            val mid=start+(end-start)/2
            applyNode(2*node,mid-start,mul[node],add[node]);applyNode(2*node+1,end-mid,mul[node],add[node])
            mul[node]=1L;add[node]=0L
        }
    }
    private fun checkRange(left:Int,right:Int){require(left>=0 && left<=right && right<=n)}
    fun affine(left:Int,right:Int,a:Long,b:Long){
        checkRange(left,right);if(left==right)return
        update(1,0,n,left,right,norm(a),norm(b))
    }
    fun rangeAdd(left:Int,right:Int,value:Long)=affine(left,right,1L,value)
    fun rangeAssign(left:Int,right:Int,value:Long)=affine(left,right,0L,value)
    private fun update(node:Int,start:Int,end:Int,left:Int,right:Int,a:Long,b:Long){
        if(right<=start || end<=left)return
        if(left<=start && end<=right){applyNode(node,end-start,a,b);return}
        push(node,start,end);val mid=start+(end-start)/2
        update(2*node,start,mid,left,right,a,b);update(2*node+1,mid,end,left,right,a,b);pull(node)
    }
    fun sum(left:Int,right:Int):Long{checkRange(left,right);return if(left==right)0 else query(1,0,n,left,right)}
    private fun query(node:Int,start:Int,end:Int,left:Int,right:Int):Long{
        if(right<=start || end<=left)return 0
        if(left<=start && end<=right)return sums[node]
        push(node,start,end);val mid=start+(end-start)/2
        return(query(2*node,start,mid,left,right)+query(2*node+1,mid,end,left,right))%MOD
    }
    fun validate(){
        fun visit(node:Int,start:Int,end:Int):Long{
            check(sums[node]in 0 until MOD && mul[node]in 0 until MOD && add[node]in 0 until MOD)
            if(end-start==1)return sums[node]
            val mid=start+(end-start)/2
            val children=(visit(2*node,start,mid)+visit(2*node+1,mid,end))%MOD
            check(sums[node]==(mul[node]*children+add[node]*((end-start).toLong()%MOD))%MOD)
            return sums[node]
        }
        if(n>0)visit(1,0,n)
    }
}
