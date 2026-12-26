package numberstudy

import java.math.BigInteger
private fun b(n:Long)=BigInteger.valueOf(n)
private fun directPrime(n:Int)=n>=2 && (2 until n).none{n%it==0}
private fun refuses(block:()->Unit){var rejected=false;try{block()}catch(_:IllegalArgumentException){rejected=true};check(rejected)}
private fun pascal(limit:Int):List<List<BigInteger>>{val rows=mutableListOf(listOf(BigInteger.ONE));for(n in 1..limit){val old=rows.last();rows.add(listOf(BigInteger.ONE)+(1 until n).map{old[it-1]+old[it]}+BigInteger.ONE)};return rows}
fun main(){
    val names=mutableListOf<String>();fun condition(name:String,block:()->Unit){block();names.add(name)}
    condition("all signed small gcd lcm and zero conventions"){
        for(a in -30L..30)for(c in -30L..30){val x=b(a);val y=b(c);check(gcd(x,y)==x.gcd(y));val expected=if(a==0L || c==0L)BigInteger.ZERO else(x/x.gcd(y)*y).abs();check(lcm(x,y)==expected)}
    }
    condition("signed Bezout identities LongMinimum and beyondLong exact"){
        for(a in -40L..40)for(c in -40L..40){val z=extendedGcd(b(a),b(c));check(b(a)*z.x+b(c)*z.y==z.gcd && z.gcd==b(a).gcd(b(c)))}
        val x=b(Long.MIN_VALUE);val y=BigInteger.ONE.shiftLeft(100)+b(123);val z=extendedGcd(x,y);check(x*z.x+y*z.y==x.gcd(y));check(gcd(x,BigInteger.ZERO)==BigInteger.ONE.shiftLeft(63))
    }
    condition("canonical residues exact modular multiplication and real overflow counterexample"){
        check(canonical(b(-10),b(7))==b(4));check(canonical(b(123),BigInteger.ONE)==BigInteger.ZERO)
        val m=b(Long.MAX_VALUE);val a=m-BigInteger.ONE;check(modMultiply(a,a,m)==BigInteger.ONE)
        val raw=a.toLong();val wrapped=raw*raw;check(b(wrapped).mod(m)!=BigInteger.ONE);check(b(1_000_000_000)*b(1_000_000_000)<b(Long.MAX_VALUE))
    }
    condition("all small powers and huge exponents versus BigInteger modPow"){
        for(a in -8L..8)for(e in 0L..20)for(m in 1L..19)check(modPower(b(a),b(e),b(m))==b(a).modPow(b(e),b(m)))
        val a=BigInteger.ONE.shiftLeft(120)+b(7);val e=BigInteger.ONE.shiftLeft(100)+b(13);val m=BigInteger.ONE.shiftLeft(127)-BigInteger.ONE;check(modPower(a,e,m)==a.modPow(e,m));check(modPower(BigInteger.ZERO,BigInteger.ZERO,BigInteger.ONE)==BigInteger.ZERO)
    }
    condition("inverse enumeration units nonunits and invalid ordinary division"){
        for(m in 2L..39)for(a in -40L..40){val want=(0L until m).firstOrNull{(b(a)*b(it)).mod(b(m))==BigInteger.ONE};if(want==null)refuses{inverse(b(a),b(m))}else check(inverse(b(a),b(m))==b(want))}
        check(modDivide(b(10),b(3),b(7))==BigInteger.ONE);check(inverse(b(3),b(10))==b(7));check(modPower(b(3),b(8),b(10))!=b(7))
    }
    condition("all small linear congruence solutions including zero coefficient"){
        for(a in -8L..8)for(c in -8L..8)for(m in 1L..14){val r=linearCongruence(b(a),b(c),b(m));val want=(0L until m).filter{(b(c)*b(it)-b(a)).mod(b(m))==BigInteger.ZERO};val actual=(0L until m).filter{r?.contains(b(it))==true};check(actual==want)}
    }
    condition("all CRT residue pairs moduli1through9 versus brute enumeration"){
        for(m in 1L..9)for(n in 1L..9)for(a in 0L until m)for(c in 0L until n){val period=lcm(b(m),b(n));val want=(0L until period.toLong()).firstOrNull{it%m==a && it%n==c};val r=crt(listOf(b(a) to b(m),b(c) to b(n)));check(if(want==null)r==null else r==Congruence(b(want),period))}
    }
    condition("CRT noncoprime contradiction empty negative and beyondLong witnesses"){
        check(crt(listOf(b(2) to b(6),b(8) to b(14)))==Congruence(b(8),b(42)));check(crt(listOf(b(1) to b(2),b(0) to b(4)))==null);check(crt(emptyList())==Congruence(b(0),b(1)));check(crt(listOf(b(-1) to b(5),b(4) to b(5)))==Congruence(b(4),b(5)))
        val mods=listOf(b(2).pow(40),b(3).pow(30),b(5).pow(25));val value=BigInteger.ONE.shiftLeft(150)+b(7);val r=checkNotNull(crt(mods.map{value to it}));check(r.period==mods.reduce(BigInteger::multiply));check(mods.all{r.residue.mod(it)==value.mod(it)})
    }
    condition("invalid modulus exponent residue table allocation and inverse policies"){
        refuses{canonical(b(1),b(0))};refuses{modPower(b(2),b(-1),b(7))};refuses{inverse(b(6),b(14))};refuses{inverse(b(1),b(1))};refuses{Congruence(b(-1),b(3))};refuses{crt(listOf(b(1) to b(0)))};refuses{sieve(-1)};refuses{sieve(Int.MAX_VALUE)}
    }
    condition("trial primality sieve every small limit independent divisors"){
        for(n in -20..1000)check(trialPrime(b(n.toLong()))==directPrime(n))
        for(n in 0..100)check(sieve(n)==(2..n).filter{directPrime(it)})
        check(sieve(100000).size==9592)
    }
    condition("MillerRabin all10000 values versus trial reference"){
        for(n in 0..9999)check(prime64(b(n.toLong()))==directPrime(n))
    }
    condition("MillerRabin Carmichael strong pseudoprimes unsigned64 endpoints"){
        for(n in listOf("341","561","1105","1729","3215031751","341550071728321","3825123056546413051","18446744073709551615"))check(!prime64(BigInteger(n)))
        for(n in listOf("2","3","37","97","2305843009213693951","18446744073709551557"))check(prime64(BigInteger(n)))
        refuses{prime64(b(-1))};refuses{prime64(BigInteger.ONE.shiftLeft(64))}
    }
    condition("factor every positive2000 reconstruct primes zero refused huge smooth"){
        for(n in 1L..2000){val factors=factorize(b(n));check(factors.fold(BigInteger.ONE){acc,(p,e)->check(directPrime(p.toInt()) && e>0);acc*p.pow(e)}==b(n))}
        check(factorize(BigInteger.ONE).isEmpty());check(factorize(b(2).pow(100)*b(3).pow(40))==listOf(b(2) to 100,b(3) to 40));refuses{factorize(b(0))};refuses{factorize(b(-1))}
    }
    condition("totient by all coprime residues and Euler unit restriction"){
        for(n in 1L..399)check(totient(b(n))==b((1L..n).count{b(it).gcd(b(n))==BigInteger.ONE}.toLong()))
        for(m in 2L..39)for(a in 0L until m)if(b(a).gcd(b(m))==BigInteger.ONE)check(modPower(b(a),totient(b(m)),b(m))==BigInteger.ONE)
        check(modPower(b(2),totient(b(4)),b(4))!=BigInteger.ONE);refuses{totient(b(0))}
    }
    condition("prime factorial tables all small Pascal and permutation products"){
        val rows=pascal(50)
        for(p in listOf(2L,3L,5L,7L,11L,17L,31L,53L)){val t=PrimeBinomial(minOf(50,p.toInt()-1),b(p))
            for(n in 0..t.limit)for(r in -1..n+1){val want=if(r !in 0..n)BigInteger.ZERO else rows[n][r].mod(b(p));check(t.choose(n,r)==want)
                val perm=if(r !in 0..n)BigInteger.ZERO else (0 until r).fold(BigInteger.ONE){acc,i->acc*b((n-i).toLong())}.mod(b(p));check(t.permutations(n,r)==perm)}}
    }
    condition("factorial prime limit query and incomplete Lucas guards"){
        refuses{PrimeBinomial(7,b(7))};refuses{PrimeBinomial(2,b(4))};refuses{PrimeBinomial(-1,b(7))};val t=PrimeBinomial(5,b(7));refuses{t.choose(-1,0)};refuses{t.choose(6,0)};refuses{t.lucas(b(10),b(3))};check(t.choose(5,6)==BigInteger.ZERO)
    }
    condition("Lucas every n150 small primes versus Pascal recurrence"){
        val rows=pascal(150)
        for(p in listOf(2L,3L,5L,7L,11L,13L)){val t=PrimeBinomial(p.toInt()-1,b(p));for(n in 0..150)for(r in 0..n+1)check(t.lucas(b(n.toLong()),b(r.toLong()))==if(r<=n)rows[n][r].mod(b(p))else BigInteger.ZERO)}
    }
    condition("corrected ten choose three huge Lucas digits and large prime table"){
        val t=PrimeBinomial(6,b(7));check(t.lucas(b(10),b(3))==BigInteger.ONE);val n=b(7).pow(100)+b(7).pow(50)+b(3);check(t.lucas(n,BigInteger.ONE)==b(3) && t.lucas(n,n)==BigInteger.ONE && t.lucas(n,b(7).pow(100))==BigInteger.ONE);check(t.lucas(b(7),BigInteger.ONE)==BigInteger.ZERO)
        val p=b(1_000_000_007);val large=PrimeBinomial(100,p);check(large.choose(100,50)==pascal(100)[100][50].mod(p));check(large.choose(0,0)==BigInteger.ONE);refuses{t.lucas(b(-1),b(0))}
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
