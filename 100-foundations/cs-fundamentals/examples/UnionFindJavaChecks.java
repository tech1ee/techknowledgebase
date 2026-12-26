package unionfindpatterns;
import java.util.ArrayList;
import java.util.List;

public final class UnionFindJavaChecks {
    private static final List<String> names=new ArrayList<>();
    private static void verify(String name,boolean ok){if(!ok)throw new AssertionError(name);names.add(name);}
    private static boolean rejects(Runnable body){try{body.run();return false;}catch(IllegalArgumentException e){return true;}}
    public static void main(String[] args) {
        verify("empty",UnionFindJava.accountsMerge(List.of()).isEmpty());
        verify("name only retained",UnionFindJava.accountsMerge(List.of(List.of("John"),List.of("John"))).equals(List.of(List.of("John"),List.of("John"))));
        verify("same name no overlap",UnionFindJava.accountsMerge(List.of(List.of("John","a"),List.of("John","b"))).size()==2);
        verify("transitive overlap",UnionFindJava.accountsMerge(List.of(List.of("J","a","b"),List.of("J","c"),List.of("J","b","d"))).equals(List.of(List.of("J","a","b","d"),List.of("J","c"))));
        verify("duplicates idempotent",UnionFindJava.accountsMerge(List.of(List.of("J","x","x"),List.of("J","x"))).equals(List.of(List.of("J","x"))));
        verify("conflicting component names",rejects(()->UnionFindJava.accountsMerge(List.of(List.of("A","x"),List.of("B","y"),List.of("A","x","y")))));
        verify("empty row rejected",rejects(()->UnionFindJava.accountsMerge(List.of(List.of()))));
        verify("empty token rejected",rejects(()->UnionFindJava.accountsMerge(List.of(List.of("A","")))));
        verify("code point ordering and opaque case",UnionFindJava.accountsMerge(List.of(List.of("N","😀","\ue000","a","A"))).equals(List.of(List.of("N","A","a","\ue000","😀"))));
        List<List<String>> original=new ArrayList<>();original.add(new ArrayList<>(List.of("J","b","a")));
        var saved=List.of(List.of("J","b","a"));UnionFindJava.accountsMerge(original);
        verify("input unchanged",original.equals(saved));
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(n->"\""+n+"\"").toList())+"]}");
    }
}
