package monotonicstacks;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class MonotonicWaterChecks {
    private MonotonicWaterChecks(){ }
    private static final List<String>NAMES=new ArrayList<>();
    private static void verify(String name,boolean value){if(!value)throw new AssertionError(name);NAMES.add(name);}
    public static void main(String[]args){
        verify("empty",MonotonicWater.trap(new int[0])==0);
        verify("zero",MonotonicWater.trap(new int[]{0,0})==0);
        verify("original basin",MonotonicWater.trap(new int[]{0,1,0,2,1,0,1,3,2,1,2,1})==6);
        verify("flat",MonotonicWater.trap(new int[]{2,2,2})==0);
        verify("mountain",MonotonicWater.trap(new int[]{1,2,3,2,1})==0);
        verify("simple bowl",MonotonicWater.trap(new int[]{2,0,2})==2);
        verify("equal walls",MonotonicWater.trap(new int[]{2,1,1,2})==2);
        verify("wide volume",MonotonicWater.trap(new int[]{Integer.MAX_VALUE,0,0,Integer.MAX_VALUE})==4294967294L);
        boolean rejected=false;try{MonotonicWater.trap(new int[]{-1});}catch(IllegalArgumentException e){rejected=true;}
        verify("domain",rejected);
        int[]a={3,0,2};int[]before=a.clone();MonotonicWater.trap(a);verify("input preserved",Arrays.equals(a,before));
        System.out.println("{\"named_Java_conditions\":"+NAMES.size()+",\"names\":["+String.join(",",NAMES.stream().map(x->"\""+x+"\"").toList())+"]}");
    }
}
