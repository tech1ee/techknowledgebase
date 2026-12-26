package slidingwindows;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class SlidingWindowJavaChecks {
    private SlidingWindowJavaChecks() { }
    private static final List<String> NAMES=new ArrayList<>();
    private static void verify(String name,boolean value){if(!value)throw new AssertionError(name);NAMES.add(name);}
    public static void main(String[] args){
        verify("maximum original",Arrays.equals(SlidingWindowJava.maxSlidingWindow(new int[]{1,3,-1,-3,5,3,6,7},3),new int[]{3,3,5,5,6,7}));
        verify("maximum duplicates",Arrays.equals(SlidingWindowJava.maxSlidingWindow(new int[]{5,5,1},2),new int[]{5,5}));
        boolean rejected=false;try{SlidingWindowJava.maxSlidingWindow(new int[0],0);}catch(IllegalArgumentException e){rejected=true;}
        verify("width validation",rejected);
        verify("no full window",SlidingWindowJava.maxSlidingWindow(new int[0],1).length==0);
        verify("unique stale index",SlidingWindowJava.lengthOfLongestSubstring("abba")==2);
        verify("UTF16 contract",SlidingWindowJava.lengthOfLongestSubstring("😀a😀")==3);
        verify("minimum cover",SlidingWindowJava.minWindow("ADOBECODEBANC","ABC").equals("BANC"));
        verify("boxed multiplicity128",SlidingWindowJava.minWindow("A".repeat(128),"A".repeat(128)).equals("A".repeat(128)));
        verify("empty target",SlidingWindowJava.minWindow("abc","").isEmpty());
        verify("missing multiplicity",SlidingWindowJava.minWindow("a","aa").isEmpty());
        System.out.println("{\"named_Java_conditions\":"+NAMES.size()+",\"names\":["+String.join(",",NAMES.stream().map(x->"\""+x+"\"").toList())+"]}");
    }
}
