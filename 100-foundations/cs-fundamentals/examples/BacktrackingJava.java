package backtrackstudy;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
public final class BacktrackingJava {
    private BacktrackingJava() {}
    public static List<List<Integer>> subsets(List<Integer> input) {
        List<Integer> values=List.copyOf(input);
        if(new HashSet<>(values).size()!=values.size())throw new IllegalArgumentException("distinct integer values required");
        List<List<Integer>> answers=new ArrayList<>();
        search(values,0,new ArrayList<>(),answers);
        return List.copyOf(answers);
    }
    private static void search(List<Integer> values,int start,List<Integer> path,List<List<Integer>> answers) {
        answers.add(List.copyOf(path));
        for(int i=start;i<values.size();i++) {
            path.add(values.get(i));
            try { search(values,i+1,path,answers); }
            finally { path.remove(path.size()-1); }
        }
    }
}
