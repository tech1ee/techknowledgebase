package topopatterns;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Set;
public final class TopologicalJava {
    private TopologicalJava() {}
    public record Alien(String order, Boolean unique, String error) {}
    public static Alien alienOrder(List<String> words) {
        Map<Integer,Set<Integer>> graph=new HashMap<>();Map<Integer,Integer> degree=new HashMap<>();
        for(String word:words) {
            if(word==null)throw new IllegalArgumentException("string words required");
            for(int point:word.codePoints().toArray()) { graph.putIfAbsent(point,new HashSet<>());degree.putIfAbsent(point,0); }
        }
        for(int i=1;i<words.size();i++) {
            int[] a=words.get(i-1).codePoints().toArray(),b=words.get(i).codePoints().toArray();int j=0;
            while(j<Math.min(a.length,b.length)&&a[j]==b[j])j++;
            if(j==Math.min(a.length,b.length)) {
                if(a.length>b.length)return new Alien(null,null,"prefix");
            } else if(graph.get(a[j]).add(b[j]))degree.put(b[j],degree.get(b[j])+1);
        }
        PriorityQueue<Integer> ready=new PriorityQueue<>();
        for(var entry:degree.entrySet())if(entry.getValue()==0)ready.add(entry.getKey());
        StringBuilder result=new StringBuilder();boolean unique=true;int count=0;
        while(!ready.isEmpty()) {
            if(ready.size()!=1)unique=false;
            int point=ready.remove();result.appendCodePoint(point);count++;
            for(int next:graph.get(point)) {
                degree.put(next,degree.get(next)-1);
                if(degree.get(next)==0)ready.add(next);
            }
        }
        return count==degree.size()?new Alien(result.toString(),unique,null):new Alien(null,null,"cycle");
    }
}
