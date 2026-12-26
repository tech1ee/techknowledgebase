package numberstudy

import java.math.BigInteger
private val ZERO=BigInteger.ZERO
private val ONE=BigInteger.ONE
private val TWO=BigInteger.TWO
private val LIMIT64=ONE.shiftLeft(64)
private fun modulus(m:BigInteger,minimum:BigInteger=ONE){require(m>=minimum)}
fun gcd(a:BigInteger,b:BigInteger):BigInteger {var x=a.abs();var y=b.abs();while(y!=ZERO){val r=x.mod(y);x=y;y=r};return x}
fun lcm(a:BigInteger,b:BigInteger)=if(a==ZERO || b==ZERO)ZERO else(a/gcd(a,b)*b).abs()
data class Bezout(val gcd:BigInteger,val x:BigInteger,val y:BigInteger)
fun extendedGcd(a:BigInteger,b:BigInteger):Bezout {
    var oldR=a.abs();var r=b.abs();var oldX=ONE;var x=ZERO;var oldY=ZERO;var y=ONE
    while(r!=ZERO){val q=oldR/r;val nextR=oldR-q*r;oldR=r;r=nextR;val nextX=oldX-q*x;oldX=x;x=nextX;val nextY=oldY-q*y;oldY=y;y=nextY}
    return Bezout(oldR,if(a.signum()>=0)oldX else -oldX,if(b.signum()>=0)oldY else -oldY)
}
fun canonical(a:BigInteger,m:BigInteger):BigInteger {modulus(m);return a.mod(m)}
fun modMultiply(a:BigInteger,b:BigInteger,m:BigInteger):BigInteger {modulus(m);return(a*b).mod(m)}
fun modPower(a:BigInteger,exponent:BigInteger,m:BigInteger):BigInteger {
    modulus(m);require(exponent>=ZERO);var result=ONE.mod(m);var base=a.mod(m);var e=exponent
    while(e>ZERO){if(e.testBit(0))result=(result*base).mod(m);e=e.shiftRight(1);if(e>ZERO)base=(base*base).mod(m)}
    return result
}
fun inverse(a:BigInteger,m:BigInteger):BigInteger {modulus(m,TWO);val z=extendedGcd(a,m);require(z.gcd==ONE){"inverse does not exist"};return z.x.mod(m)}
fun modDivide(a:BigInteger,b:BigInteger,m:BigInteger)=modMultiply(a,inverse(b,m),m)
data class Congruence(val residue:BigInteger,val period:BigInteger){
    init{modulus(period);require(residue>=ZERO && residue<period)}
    fun contains(value:BigInteger)=(value-residue).mod(period)==ZERO
}
fun linearCongruence(a:BigInteger,b:BigInteger,m:BigInteger):Congruence? {
    modulus(m);val g=gcd(b,m);if(a.mod(g)!=ZERO)return null
    val period=m/g;val residue=if(period==ONE)ZERO else(a/g*inverse(b/g,period)).mod(period)
    return Congruence(residue,period)
}
fun crt(equations:List<Pair<BigInteger,BigInteger>>):Congruence? {
    var r=ZERO;var M=ONE
    for((raw,m)in equations){
        modulus(m);val a=raw.mod(m);val g=gcd(M,m);val difference=a-r
        if(difference.mod(g)!=ZERO)return null
        val reduced=m/g;val k=if(reduced==ONE)ZERO else(difference/g*inverse(M/g,reduced)).mod(reduced)
        val period=M*reduced;r=(r+M*k).mod(period);M=period
    }
    return Congruence(r,M)
}
fun trialPrime(n:BigInteger):Boolean {
    if(n<TWO)return false;if(n.mod(TWO)==ZERO)return n==TWO
    var d=BigInteger.valueOf(3)
    while(d<=n/d){if(n.mod(d)==ZERO)return false;d+=TWO};return true
}
fun prime64(n:BigInteger):Boolean {
    require(n>=ZERO && n<LIMIT64)
    val bases=listOf(2,3,5,7,11,13,17,19,23,29,31,37).map{BigInteger.valueOf(it.toLong())}
    if(n<TWO)return false
    for(p in bases)if(n.mod(p)==ZERO)return n==p
    var d=n-ONE;var s=0
    while(!d.testBit(0)){d=d.shiftRight(1);s++}
    for(a in bases){
        var x=modPower(a,d,n)
        if(x==ONE || x==n-ONE)continue
        var passes=false
        for(j in 1 until s){x=(x*x).mod(n);if(x==n-ONE){passes=true;break}}
        if(!passes)return false
    }
    return true
}
fun sieve(limit:Int):List<Int>{
    require(limit>=0 && limit<Int.MAX_VALUE)
    val flags=BooleanArray(limit+1){true};flags[0]=false;if(limit>=1)flags[1]=false
    var p=2
    while(p<=limit/p){if(flags[p]){var multiple=p.toLong()*p;while(multiple<=limit){flags[multiple.toInt()]=false;multiple+=p}};p++}
    return (2..limit).filter{flags[it]}
}
fun factorize(input:BigInteger):List<Pair<BigInteger,Int>> {
    require(input>=ONE);var n=input;var d=TWO;val factors=mutableListOf<Pair<BigInteger,Int>>()
    while(d<=n/d){var exponent=0;while(n.mod(d)==ZERO){n/=d;exponent++};if(exponent>0)factors.add(d to exponent);d=if(d==TWO)BigInteger.valueOf(3)else d+TWO}
    if(n>ONE)factors.add(n to 1)
    return factors
}
fun totient(n:BigInteger):BigInteger {require(n>=ONE);var result=n;for((p,_)in factorize(n))result-=result/p;return result}
class PrimeBinomial(val limit:Int,val prime:BigInteger){
    private val factorial:Array<BigInteger>
    private val inverseFactorial:Array<BigInteger>
    init{
        require(limit>=0 && limit<Int.MAX_VALUE && prime64(prime) && BigInteger.valueOf(limit.toLong())<prime)
        factorial=Array(limit+1){ONE};inverseFactorial=Array(limit+1){ONE}
        for(i in 1..limit)factorial[i]=(factorial[i-1]*BigInteger.valueOf(i.toLong())).mod(prime)
        inverseFactorial[limit]=modPower(factorial[limit],prime-TWO,prime)
        for(i in limit downTo 1)inverseFactorial[i-1]=(inverseFactorial[i]*BigInteger.valueOf(i.toLong())).mod(prime)
    }
    private fun valid(n:Int,r:Int):Boolean {require(n in 0..limit);return r in 0..n}
    fun choose(n:Int,r:Int):BigInteger=if(!valid(n,r))ZERO else(factorial[n]*inverseFactorial[r]*inverseFactorial[n-r]).mod(prime)
    fun permutations(n:Int,r:Int):BigInteger=if(!valid(n,r))ZERO else(factorial[n]*inverseFactorial[n-r]).mod(prime)
    fun lucas(inputN:BigInteger,inputR:BigInteger):BigInteger {
        require(inputN>=ZERO && inputR>=ZERO && BigInteger.valueOf(limit.toLong())==prime-ONE)
        if(inputR>inputN)return ZERO
        var n=inputN;var r=inputR;var result=ONE
        while(n>ZERO || r>ZERO){val ni=n.mod(prime).intValueExact();val ri=r.mod(prime).intValueExact();if(ri>ni)return ZERO;result=(result*choose(ni,ri)).mod(prime);n/=prime;r/=prime}
        return result
    }
}
