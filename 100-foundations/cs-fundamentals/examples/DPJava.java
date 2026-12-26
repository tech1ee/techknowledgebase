package dpstudy;

import java.math.BigInteger;
import java.util.Arrays;

public final class DPJava {
    private DPJava() {}
    private static void index(int n) {
        if (n < 0 || n == Integer.MAX_VALUE) throw new IllegalArgumentException("nonnegative allocatable index required");
    }
    public static BigInteger fibMemo(int n) {
        index(n);
        return memo(n,new BigInteger[n+1]);
    }
    private static BigInteger memo(int n, BigInteger[] values) {
        if (values[n] != null) return values[n];
        values[n] = n < 2 ? BigInteger.valueOf(n) : memo(n-1,values).add(memo(n-2,values));
        return values[n];
    }
    public static BigInteger fibTab(int n) {
        index(n);
        BigInteger[] values = new BigInteger[n+1];
        Arrays.fill(values,BigInteger.ZERO);
        if (n > 0) values[1] = BigInteger.ONE;
        for (int k=2;k<=n;k++) values[k]=values[k-1].add(values[k-2]);
        return values[n];
    }
    public static BigInteger fibRolling(int n) {
        index(n);
        BigInteger a=BigInteger.ZERO,b=BigInteger.ONE;
        for (int k=0;k<n;k++) { BigInteger next=a.add(b); a=b; b=next; }
        return a;
    }
    public static BigInteger stairs(int n) {
        index(n);
        BigInteger a=BigInteger.ONE,b=BigInteger.ONE;
        for (int k=0;k<n;k++) { BigInteger next=a.add(b); a=b; b=next; }
        return a;
    }
    public static Integer minCoins(int[] coins,int amount) {
        index(amount);
        int[] types=Arrays.stream(coins).distinct().sorted().toArray();
        for (int c:types) if (c<=0) throw new IllegalArgumentException("positive coins required");
        Integer[] best=new Integer[amount+1];
        best[0]=0;
        for (int a=1;a<=amount;a++) for (int c:types) {
            if (c>a) break;
            Integer prior=best[a-c];
            if (prior!=null && (best[a]==null || prior+1<best[a])) best[a]=prior+1;
        }
        return best[amount];
    }
}
