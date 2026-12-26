package pointerpatterns;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class TwoPointerJavaChecks {
    private TwoPointerJavaChecks() { }
    private static final List<String> NAMES = new ArrayList<>();
    private static void verify(String name, boolean value) { if (!value) throw new AssertionError(name); NAMES.add(name); }
    public static void main(String[] args) {
        verify("original one based pair", Arrays.equals(TwoPointerJava.twoSum(new int[] {2,7,11,15},9),new int[] {1,2}));
        verify("single position rejected", Arrays.equals(TwoPointerJava.twoSum(new int[] {2},4),new int[] {-1,-1}));
        verify("empty pair", Arrays.equals(TwoPointerJava.twoSum(new int[] {},0),new int[] {-1,-1}));
        verify("wide pair", Arrays.equals(TwoPointerJava.twoSum(new int[] {Integer.MAX_VALUE,Integer.MAX_VALUE},4294967294L),new int[] {1,2}));
        verify("no wrapped false pair", Arrays.equals(TwoPointerJava.twoSum(new int[] {Integer.MAX_VALUE,Integer.MAX_VALUE},-2),new int[] {-1,-1}));
        verify("zero triples", TwoPointerJava.threeSum(new int[] {0,0,0,0}).equals(List.of(List.of(0,0,0))));
        int[] input = {-1,0,1,2,-1,-4}; int[] before = input.clone();
        verify("original triples", TwoPointerJava.threeSum(input).equals(List.of(List.of(-1,-1,2),List.of(-1,0,1))) && Arrays.equals(input,before));
        verify("MIN negation avoided", TwoPointerJava.threeSum(new int[] {Integer.MIN_VALUE,1,Integer.MAX_VALUE}).equals(List.of(List.of(Integer.MIN_VALUE,1,Integer.MAX_VALUE))) && TwoPointerJava.threeSum(new int[] {Integer.MIN_VALUE,Integer.MIN_VALUE,0}).isEmpty());
        TwoPointerJava.Node a = new TwoPointerJava.Node(7), b = new TwoPointerJava.Node(7); a.next=b;
        verify("equal payload acyclic", !TwoPointerJava.hasCycle(a)); b.next=a;
        verify("cycle identity", TwoPointerJava.hasCycle(a));
        System.out.println("{\"named_Java_conditions\":"+NAMES.size()+",\"names\":["+String.join(",",NAMES.stream().map(x->"\""+x+"\"").toList())+"]}");
    }
}
