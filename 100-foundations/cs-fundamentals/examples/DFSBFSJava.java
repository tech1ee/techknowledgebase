package dfbpatterns;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
public final class DFSBFSJava {
    private DFSBFSJava() {}
    public static final class Tree {
        public final int value;
        public Tree left;
        public Tree right;
        public Tree(int value) { this.value=value; }
    }
    public static List<List<Integer>> levelOrder(Tree root) {
        List<List<Integer>> result=new ArrayList<>();
        if(root==null)return List.of();
        ArrayDeque<Tree> queue=new ArrayDeque<>();queue.addLast(root);
        while(!queue.isEmpty()) {
            int count=queue.size();List<Integer> level=new ArrayList<>();
            for(int i=0;i<count;i++) {
                Tree node=queue.removeFirst();level.add(node.value);
                if(node.left!=null)queue.addLast(node.left);
                if(node.right!=null)queue.addLast(node.right);
            }
            result.add(List.copyOf(level));
        }
        return List.copyOf(result);
    }
    private record Cell(int row,int column) {}
    public static int numberIslands(char[][] grid) {
        int width=grid.length==0?0:grid[0].length;
        for(char[] row:grid) {
            if(row.length!=width)throw new IllegalArgumentException("rectangular grid required");
            for(char value:row)if(value!='0'&&value!='1')throw new IllegalArgumentException("binary character grid required");
        }
        boolean[][] seen=new boolean[grid.length][width];int count=0;
        int[][] moves={{1,0},{-1,0},{0,1},{0,-1}};
        for(int r=0;r<grid.length;r++)for(int c=0;c<width;c++)if(grid[r][c]=='1'&&!seen[r][c]) {
            count++;ArrayDeque<Cell> stack=new ArrayDeque<>();stack.addLast(new Cell(r,c));seen[r][c]=true;
            while(!stack.isEmpty()) {
                Cell cell=stack.removeLast();
                for(int[] move:moves) {
                    int y=cell.row()+move[0],x=cell.column()+move[1];
                    if(y>=0&&y<grid.length&&x>=0&&x<width&&grid[y][x]=='1'&&!seen[y][x]) {
                        seen[y][x]=true;stack.addLast(new Cell(y,x));
                    }
                }
            }
        }
        return count;
    }
}
