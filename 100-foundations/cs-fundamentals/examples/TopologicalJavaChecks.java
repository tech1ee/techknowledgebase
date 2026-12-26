package topopatterns;
import java.util.ArrayList;
import java.util.List;
public final class TopologicalJavaChecks {
    private TopologicalJavaChecks() {}
    public static void main(String[] args) {
        List<String> names=new ArrayList<>();
        java.util.function.BiConsumer<String,Boolean> verify=(name,okay)->{if(!okay)throw new AssertionError(name);names.add(name);};
        verify.accept("original dictionary",TopologicalJava.alienOrder(List.of("wrt","wrf","er","ett","rftt")).equals(new TopologicalJava.Alien("wertf",true,null)));
        var prefix=TopologicalJava.alienOrder(List.of("abc","ab"));
        verify.accept("prefix error distinct from empty success",prefix.order()==null && prefix.unique()==null && prefix.error().equals("prefix"));
        verify.accept("cycle error",TopologicalJava.alienOrder(List.of("z","x","z")).error().equals("cycle"));
        verify.accept("empty valid alphabet",TopologicalJava.alienOrder(List.of()).equals(new TopologicalJava.Alien("",true,null)));
        verify.accept("first difference only",TopologicalJava.alienOrder(List.of("az","ba","zb")).equals(new TopologicalJava.Alien("abz",true,null)));
        verify.accept("repeated inferred edge",TopologicalJava.alienOrder(List.of("za","zb","ca","cb")).equals(new TopologicalJava.Alien("abzc",false,null)));
        verify.accept("isolated symbols not word internal order",TopologicalJava.alienOrder(List.of("cba")).equals(new TopologicalJava.Alien("abc",false,null)));
        verify.accept("Unicode precedence and count",TopologicalJava.alienOrder(List.of("\ue000","😀")).equals(new TopologicalJava.Alien("\ue000😀",true,null)));
        verify.accept("Unicode codepoint canonical tie",TopologicalJava.alienOrder(List.of("😀\ue000")).equals(new TopologicalJava.Alien("\ue000😀",false,null)));
        var words=new ArrayList<>(List.of("a","a"));var before=List.copyOf(words);TopologicalJava.alienOrder(words);
        verify.accept("duplicate words preserve input",words.equals(before));
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+names.stream().map(s->"\""+s+"\"").collect(java.util.stream.Collectors.joining(","))+"]}");
    }
}
