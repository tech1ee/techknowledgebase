package mitmpatterns;
import java.math.BigInteger;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class MITMJavaChecks {
    private static final List<String> names=new ArrayList<>();
    private static void verify(String name,boolean ok){if(!ok)throw new AssertionError(name);names.add(name);}
    private static boolean rejects(Runnable body){try{body.run();return false;}catch(IllegalArgumentException e){return true;}}
    public static void main(String[] args) {
        verify("original frequency example",MITMJava.fourSumCount(new int[]{1,2},new int[]{-2,-1},new int[]{-1,2},new int[]{0,2},8).equals(BigInteger.TWO));
        verify("duplicate index multiplicities",MITMJava.fourSumCount(new int[2],new int[2],new int[2],new int[2],8).equals(BigInteger.valueOf(16)));
        verify("pair sum overflow false match",MITMJava.fourSumCount(new int[]{Integer.MAX_VALUE},new int[]{1},new int[]{Integer.MAX_VALUE},new int[]{1},2).equals(BigInteger.ZERO));
        verify("pair minimum sum wide",MITMJava.fourSumCount(new int[]{Integer.MIN_VALUE},new int[]{Integer.MIN_VALUE},new int[]{0},new int[]{0},2).equals(BigInteger.ZERO));
        verify("wide complement exact match",MITMJava.fourSumCount(new int[]{Integer.MAX_VALUE},new int[]{1},new int[]{Integer.MIN_VALUE},new int[]{0},2).equals(BigInteger.ONE));
        verify("unequal array products",MITMJava.fourSumCount(new int[3],new int[4],new int[1],new int[2],14).equals(BigInteger.valueOf(24)));
        int n=216;
        verify("count beyond Int",MITMJava.fourSumCount(new int[n],new int[n],new int[n],new int[n],2L*n*n).equals(BigInteger.valueOf(n).pow(4)));
        verify("empty answer before probes",MITMJava.fourSumCount(new int[5],new int[5],new int[0],new int[2],0).equals(BigInteger.ZERO));
        verify("pair budget and null domain",rejects(()->MITMJava.fourSumCount(new int[1],new int[1],new int[1],new int[1],1))&&rejects(()->MITMJava.fourSumCount(null,new int[0],new int[0],new int[0],0)));
        int[] a={2,1};int[] before=a.clone();MITMJava.fourSumCount(a,new int[]{-2,-1},new int[]{0},new int[]{0},5);
        verify("caller order unchanged",Arrays.equals(a,before));
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(nm->"\""+nm+"\"").toList())+"]}");
    }
}
