package bitpatterns;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class BitPatternJavaChecks {
    private static final List<String> names=new ArrayList<>();
    private static void verify(String name,boolean ok){if(!ok)throw new AssertionError(name);names.add(name);}
    private static boolean rejects(Runnable body){try{body.run();return false;}catch(IllegalArgumentException e){return true;}}
    public static void main(String[] args) {
        verify("counting table",Arrays.equals(BitPatternJava.countBits(5,6),new int[]{0,1,1,2,1,2}));
        verify("zero output entry",Arrays.equals(BitPatternJava.countBits(0,1),new int[]{0}));
        verify("negative n",rejects(()->BitPatternJava.countBits(-1,2)));
        verify("entry budget",rejects(()->BitPatternJava.countBits(5,5))&&rejects(()->BitPatternJava.countBits(0,0)));
        verify("n plus one overflow guarded",rejects(()->BitPatternJava.countBits(Integer.MAX_VALUE,Integer.MAX_VALUE)));
        int[] table=BitPatternJava.countBits(1000,1001);boolean all=true;
        for(int i=0;i<table.length;i++)if(table[i]!=Integer.toBinaryString(i).replace("0","").length())all=false;
        verify("all thousand entries",all);
        verify("signed fixed width population",Integer.bitCount(-1)==32&&Integer.bitCount(Integer.MIN_VALUE)==1);
        verify("raw shift count and signed quotient",(1<<32)==1&&(1<<-1)==Integer.MIN_VALUE&&(-3>>1)==-2&&-3/2==-1);
        verify("parenthesized bit comparison",(6&1)==0);
        verify("bit reversal differs from byte reversal",Integer.reverse(1)==Integer.MIN_VALUE&&Integer.reverseBytes(1)==0x01000000);
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(n->"\""+n+"\"").toList())+"]}");
    }
}
