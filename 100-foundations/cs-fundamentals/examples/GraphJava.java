import java.util.*;

/** Integer-vertex directed graph snapshot; complete BFS and frame DFS. */
public final class GraphJava {
    private final List<List<Integer>> rows;
    public GraphJava(int size, int[][] edges) {
        if(size<0)throw new IllegalArgumentException("negative size");
        List<List<Integer>> building=new ArrayList<>();
        for(int i=0;i<size;i++)building.add(new ArrayList<>());
        for(int[] edge:edges){
            if(edge.length!=2)throw new IllegalArgumentException("two endpoints required");
            for(int v:edge)if(v<0||v>=size)throw new IllegalArgumentException("vertex outside graph");
            building.get(edge[0]).add(edge[1]);
        }
        rows=building.stream().map(List::copyOf).toList();
    }
    private void vertex(int v){if(v<0||v>=rows.size())throw new IllegalArgumentException("vertex outside graph");}
    public int[] distances(int start){
        vertex(start);int[] distance=new int[rows.size()];Arrays.fill(distance,-1);
        ArrayDeque<Integer> queue=new ArrayDeque<>();queue.addLast(start);distance[start]=0;
        while(!queue.isEmpty()){
            int u=queue.removeFirst();
            for(int v:rows.get(u))if(distance[v]==-1){distance[v]=distance[u]+1;queue.addLast(v);}
        }
        return distance;
    }
    private static final class Frame {final int vertex;int next;Frame(int vertex){this.vertex=vertex;}}
    public List<Integer> dfs(int start){
        vertex(start);boolean[] seen=new boolean[rows.size()];seen[start]=true;
        List<Integer> order=new ArrayList<>();order.add(start);
        ArrayDeque<Frame> stack=new ArrayDeque<>();stack.addLast(new Frame(start));
        while(!stack.isEmpty()){
            Frame f=stack.getLast();
            if(f.next==rows.get(f.vertex).size()){stack.removeLast();continue;}
            int v=rows.get(f.vertex).get(f.next++);
            if(!seen[v]){seen[v]=true;order.add(v);stack.addLast(new Frame(v));}
        }
        return order;
    }
    private static void check(boolean test){if(!test)throw new AssertionError();}
    public static void main(String[] args){
        List<String> names=new ArrayList<>();
        GraphJava diamond=new GraphJava(5,new int[][]{{0,1},{0,2},{1,3},{2,3}});
        check(Arrays.equals(diamond.distances(0),new int[]{0,1,1,2,-1}));names.add("BFS diamond distances and unreachable");
        check(diamond.dfs(0).equals(List.of(0,1,3,2)));names.add("DFS frame discovery matches recursive order");
        check(diamond.distances(3)[0]==-1);names.add("directed edge orientation");
        int[][] edges={{0,1}};GraphJava copied=new GraphJava(2,edges);edges[0][1]=0;check(copied.distances(0)[1]==1);names.add("snapshot owns copied edge data");
        check(new GraphJava(1,new int[][]{{0,0},{0,0}}).dfs(0).equals(List.of(0)));names.add("self loops and duplicate arcs visit once");
        int[][] chain=new int[19999][2];for(int i=0;i<chain.length;i++){chain[i][0]=i;chain[i][1]=i+1;}
        check(new GraphJava(20000,chain).dfs(0).size()==20000);names.add("deep iterative chain no recursive frames");
        boolean caught=false;try{new GraphJava(0,new int[0][]).distances(0);}catch(IllegalArgumentException expected){caught=true;}check(caught);names.add("empty invalid source checked");
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":[\""+String.join("\",\"",names)+"\"]}");
    }
}
