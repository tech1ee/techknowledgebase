package mitmpatterns;
import java.math.BigInteger;
import java.util.HashMap;
import java.util.Map;
public final class MITMJava {
    private MITMJava() {}
    public static BigInteger fourSumCount(int[] a,int[] b,int[] c,int[] d,long maxPairProbes) {
        if(a==null||b==null||c==null||d==null||maxPairProbes<0)
            throw new IllegalArgumentException("arrays and nonnegative pair-probe budget required");
        if(a.length==0||b.length==0||c.length==0||d.length==0)return BigInteger.ZERO;
        long p=(long)a.length*b.length,q=(long)c.length*d.length;
        if(p+q>maxPairProbes)throw new IllegalArgumentException("pair-probe budget exceeded");
        if(p>q){int[] t=a;a=c;c=t;t=b;b=d;d=t;}
        Map<Long,Long> counts=new HashMap<>();
        for(int x:a)for(int y:b)counts.merge((long)x+y,1L,Long::sum);
        BigInteger result=BigInteger.ZERO;
        for(int x:c)for(int y:d)result=result.add(BigInteger.valueOf(counts.getOrDefault(-((long)x+y),0L)));
        return result;
    }
}
