package dfbpatterns;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
public final class DFSBFSJavaChecks {
    private DFSBFSJavaChecks() {}
    public static void main(String[] args) {
        List<String> names=new ArrayList<>();
        java.util.function.BiConsumer<String,Boolean> verify=(name,okay)->{if(!okay)throw new AssertionError(name);names.add(name);};
        var root=new DFSBFSJava.Tree(1);root.left=new DFSBFSJava.Tree(2);root.right=new DFSBFSJava.Tree(3);root.left.left=new DFSBFSJava.Tree(4);
        verify.accept("level boundary",DFSBFSJava.levelOrder(root).equals(List.of(List.of(1),List.of(2,3),List.of(4))));
        verify.accept("empty tree",DFSBFSJava.levelOrder(null).isEmpty());
        var same=new DFSBFSJava.Tree(7);same.left=new DFSBFSJava.Tree(7);same.right=new DFSBFSJava.Tree(7);
        verify.accept("distinct equal payload nodes",DFSBFSJava.levelOrder(same).equals(List.of(List.of(7),List.of(7,7))));
        char[][] grid={"110".toCharArray(),"100".toCharArray(),"001".toCharArray()};char[][] before=Arrays.stream(grid).map(char[]::clone).toArray(char[][]::new);
        verify.accept("island components",DFSBFSJava.numberIslands(grid)==2);
        verify.accept("grid caller ownership",Arrays.deepEquals(grid,before));
        verify.accept("empty grid",DFSBFSJava.numberIslands(new char[0][])==0);
        verify.accept("diagonal is separate",DFSBFSJava.numberIslands(new char[][]{"10".toCharArray(),"01".toCharArray()})==2);
        boolean ragged=false;try{DFSBFSJava.numberIslands(new char[][]{"10".toCharArray(),"1".toCharArray()});}catch(IllegalArgumentException expected){ragged=true;}verify.accept("rectangle contract",ragged);
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+names.stream().map(s->"\""+s+"\"").collect(java.util.stream.Collectors.joining(","))+"]}");
    }
}
