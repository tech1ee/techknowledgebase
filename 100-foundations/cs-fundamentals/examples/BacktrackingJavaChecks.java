package backtrackstudy;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
public final class BacktrackingJavaChecks {
    private BacktrackingJavaChecks() {}
    public static void main(String[] args) {
        List<String> names=new ArrayList<>();
        java.util.function.BiConsumer<String,Boolean> verify=(name,okay)->{if(!okay)throw new AssertionError(name);names.add(name);};
        verify.accept("empty identity",BacktrackingJava.subsets(List.of()).equals(List.of(List.of())));
        verify.accept("complete subset count",BacktrackingJava.subsets(List.of(1,2,3)).size()==8);
        verify.accept("negative values",BacktrackingJava.subsets(List.of(-2,1)).contains(List.of(-2,1)));
        var input=new ArrayList<>(List.of(3,1,2));var before=List.copyOf(input);var answer=BacktrackingJava.subsets(input);
        verify.accept("input ownership",input.equals(before));input.add(9);
        verify.accept("answer snapshots",answer.size()==8 && answer.contains(List.of(3,1)));
        verify.accept("all binary choices",Set.copyOf(BacktrackingJava.subsets(List.of(1,2))).equals(Set.of(List.of(),List.of(1),List.of(2),List.of(1,2))));
        boolean duplicate=false;try{BacktrackingJava.subsets(List.of(1,1));}catch(IllegalArgumentException expected){duplicate=true;}verify.accept("distinct identity",duplicate);
        boolean immutable=false;try{answer.get(1).add(0);}catch(UnsupportedOperationException expected){immutable=true;}verify.accept("immutable answer rows",immutable);
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+names.stream().map(s->"\""+s+"\"").collect(java.util.stream.Collectors.joining(","))+"]}");
    }
}
