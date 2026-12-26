package bitpatterns;
public final class BitPatternJava {
    private BitPatternJava() {}
    public static int[] countBits(int n,int maxEntries) {
        if(n<0||maxEntries<0||(long)n+1>maxEntries)
            throw new IllegalArgumentException("output exceeds entry budget or invalid size");
        int[] result=new int[n+1];
        for(int i=1;i<=n;i++)result[i]=result[i>>>1]+(i&1);
        return result;
    }
}
