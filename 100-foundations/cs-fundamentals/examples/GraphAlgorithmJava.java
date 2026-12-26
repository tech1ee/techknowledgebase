import java.math.BigInteger;
import java.util.*;

/** Exact nonnegative shortest routes on a copied directed integer-vertex graph. */
public final class GraphAlgorithmJava {
    public record Edge(int from,int to,BigInteger weight) {}
    public record Route(BigInteger cost,List<Integer> vertices,List<Integer> edgeIds) {
        public Route {vertices=List.copyOf(vertices);edgeIds=List.copyOf(edgeIds);}
    }
    private record Arc(int to,BigInteger weight,int id) {}
    private record Pending(BigInteger distance,int vertex) {}
    private final List<List<Arc>> rows;
    public GraphAlgorithmJava(int size,List<Edge> edges){
        if(size<0)throw new IllegalArgumentException("negative vertex count");
        List<List<Arc>> building=new ArrayList<>();for(int v=0;v<size;v++)building.add(new ArrayList<>());
        int id=0;
        for(Edge edge:edges){
            if(edge.from()<0||edge.from()>=size||edge.to()<0||edge.to()>=size||edge.weight().signum()<0)
                throw new IllegalArgumentException("valid vertices and nonnegative weights required");
            building.get(edge.from()).add(new Arc(edge.to(),edge.weight(),id++));
        }
        rows=building.stream().map(List::copyOf).toList();
    }
    private void vertex(int v){if(v<0||v>=rows.size())throw new IllegalArgumentException("invalid vertex");}
    public Route route(int start,int target){
        vertex(start);vertex(target);
        BigInteger[] distance=new BigInteger[rows.size()];distance[start]=BigInteger.ZERO;
        int[] parent=new int[rows.size()],parentEdge=new int[rows.size()];Arrays.fill(parent,-1);
        PriorityQueue<Pending> queue=new PriorityQueue<>(Comparator.comparing(Pending::distance).thenComparingInt(Pending::vertex));
        queue.add(new Pending(BigInteger.ZERO,start));
        while(!queue.isEmpty()){
            Pending item=queue.remove();int u=item.vertex();
            if(!item.distance().equals(distance[u]))continue;
            if(u==target){
                List<Integer> vertices=new ArrayList<>(),edgeIds=new ArrayList<>();vertices.add(u);
                while(u!=start){edgeIds.add(parentEdge[u]);u=parent[u];vertices.add(u);}
                Collections.reverse(vertices);Collections.reverse(edgeIds);
                return new Route(item.distance(),vertices,edgeIds);
            }
            for(Arc arc:rows.get(u)){
                BigInteger candidate=item.distance().add(arc.weight());
                if(distance[arc.to()]==null||candidate.compareTo(distance[arc.to()])<0){
                    distance[arc.to()]=candidate;parent[arc.to()]=u;parentEdge[arc.to()]=arc.id();
                    queue.add(new Pending(candidate,arc.to()));
                }
            }
        }
        return null;
    }
    private static Edge edge(int u,int v,long w){return new Edge(u,v,BigInteger.valueOf(w));}
    private static void check(boolean value){if(!value)throw new AssertionError();}
    public static void main(String[] args){
        List<String> names=new ArrayList<>();
        GraphAlgorithmJava g=new GraphAlgorithmJava(4,List.of(edge(0,1,10),edge(0,2,1),edge(2,1,1)));
        check(g.route(0,1).equals(new Route(BigInteger.TWO,List.of(0,2,1),List.of(1,2))));names.add("target first discovery is not settled route");
        check(g.route(0,3)==null&&g.route(0,0).equals(new Route(BigInteger.ZERO,List.of(0),List.of())));names.add("unreachable and valid source itself");
        BigInteger huge=BigInteger.ONE.shiftLeft(100);
        check(new GraphAlgorithmJava(3,List.of(new Edge(0,1,huge),new Edge(1,2,huge))).route(0,2).cost().equals(huge.shiftLeft(1)));names.add("exact arithmetic beyond Long");
        check(new GraphAlgorithmJava(2,List.of(edge(0,1,9),edge(0,1,0),edge(1,0,0))).route(0,1).edgeIds().equals(List.of(1)));names.add("zero cycles and parallel edge identity");
        List<Edge> input=new ArrayList<>(List.of(edge(0,1,2)));GraphAlgorithmJava copy=new GraphAlgorithmJava(2,input);input.clear();check(copy.route(0,1).cost().equals(BigInteger.TWO));
        boolean immutable=false;try{copy.route(0,1).vertices().add(99);}catch(UnsupportedOperationException expected){immutable=true;}check(immutable);names.add("copied graph and immutable route output");
        boolean refused=false;try{new GraphAlgorithmJava(3,List.of(edge(1,2,-1)));}catch(IllegalArgumentException expected){refused=true;}check(refused);names.add("unreachable negative edge rejected");
        refused=false;try{new GraphAlgorithmJava(0,List.of()).route(0,0);}catch(IllegalArgumentException expected){refused=true;}check(refused);names.add("invalid empty self query rejected");
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");
    }
}
