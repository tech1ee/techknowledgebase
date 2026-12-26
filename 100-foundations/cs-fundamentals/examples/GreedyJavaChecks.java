package greedystudy;
import java.util.ArrayList;
import java.util.List;
public final class GreedyJavaChecks {
    private GreedyJavaChecks() {}
    public static void main(String[] args) {
        List<String> names=new ArrayList<>();
        java.util.function.BiConsumer<String,Boolean> verify=(name,okay)->{if(!okay)throw new AssertionError(name);names.add(name);};
        verify.accept("negative times",GreedyJava.activities(List.of(new GreedyJava.Slot(-5,-3),new GreedyJava.Slot(-3,-1))).equals(List.of(0,1)));
        verify.accept("extreme comparator endpoints",GreedyJava.activities(List.of(new GreedyJava.Slot(0,Long.MAX_VALUE),new GreedyJava.Slot(Long.MIN_VALUE,-1))).equals(List.of(1,0)));
        verify.accept("empty input",GreedyJava.activities(List.of()).isEmpty());
        verify.accept("indexed duplicates",GreedyJava.activities(List.of(new GreedyJava.Slot(0,1),new GreedyJava.Slot(0,1),new GreedyJava.Slot(1,2))).equals(List.of(0,2)));
        verify.accept("exchange replacement",GreedyJava.activities(List.of(new GreedyJava.Slot(0,3),new GreedyJava.Slot(0,1),new GreedyJava.Slot(1,3))).equals(List.of(1,2)));
        List<GreedyJava.Slot> values=new ArrayList<>(List.of(new GreedyJava.Slot(2,3),new GreedyJava.Slot(1,2)));List<GreedyJava.Slot> before=List.copyOf(values);
        GreedyJava.activities(values);verify.accept("input ownership",values.equals(before));
        boolean zero=false;try {new GreedyJava.Slot(0,0);}catch(IllegalArgumentException expected){zero=true;}verify.accept("positive duration",zero);
        boolean reversed=false;try {new GreedyJava.Slot(2,1);}catch(IllegalArgumentException expected){reversed=true;}verify.accept("ordered endpoints",reversed);
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+names.stream().map(s->"\""+s+"\"").collect(java.util.stream.Collectors.joining(","))+"]}");
    }
}
