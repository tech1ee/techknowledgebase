import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class IntervalInsert {
    private IntervalInsert() {}
    private static void require(boolean value,String message) {
        if(!value)throw new IllegalArgumentException(message);
    }
    private static void row(int[] value) {
        require(value!=null && value.length==2 && value[0]<=value[1],"ordered endpoint pair required");
    }
    public static int[][] insert(int[][] intervals,int[] newInterval) {
        require(intervals!=null,"interval array required");
        row(newInterval);
        for(int i=0;i<intervals.length;i++) {
            row(intervals[i]);
            if(i>0)require(intervals[i-1][1]<intervals[i][0],"canonical sorted closed intervals required");
        }
        int start=newInterval[0],end=newInterval[1],i=0;
        List<int[]> result=new ArrayList<>();
        while(i<intervals.length && intervals[i][1]<start)result.add(intervals[i++].clone());
        while(i<intervals.length && intervals[i][0]<=end) {
            start=Math.min(start,intervals[i][0]);
            end=Math.max(end,intervals[i][1]);
            i++;
        }
        result.add(new int[]{start,end});
        while(i<intervals.length)result.add(intervals[i++].clone());
        return result.toArray(new int[0][]);
    }
    private static void check(boolean value) { if(!value)throw new AssertionError(); }
    public static void main(String[] args) {
        check(Arrays.deepEquals(insert(new int[][]{{1,3},{6,9}},new int[]{2,5}),new int[][]{{1,5},{6,9}}));
        check(Arrays.deepEquals(insert(new int[][]{{1,2},{3,5},{6,7},{8,10},{12,16}},new int[]{4,8}),new int[][]{{1,2},{3,10},{12,16}}));
        check(Arrays.deepEquals(insert(new int[0][],new int[]{1,1}),new int[][]{{1,1}}));
        int[][] rows={{1,2},{6,8}};int[] added={3,4};int[][] result=insert(rows,added);result[0][1]=99;result[1][1]=100;
        check(Arrays.deepEquals(rows,new int[][]{{1,2},{6,8}})&&Arrays.equals(added,new int[]{3,4}));
        System.out.println("4 Java interval main assertions passed");
    }
}
