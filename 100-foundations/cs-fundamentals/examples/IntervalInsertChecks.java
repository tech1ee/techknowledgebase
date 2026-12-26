import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class IntervalInsertChecks {
    private static final List<String> NAMES=new ArrayList<>();
    private static void condition(String name,boolean value){if(!value)throw new AssertionError(name);NAMES.add(name);}
    private static boolean rejected(int[][] rows,int[] added){try{IntervalInsert.insert(rows,added);return false;}catch(IllegalArgumentException e){return true;}}
    public static void main(String[] args){
        condition("canonical insertion",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{1,3},{6,9}},new int[]{2,5}),new int[][]{{1,5},{6,9}}));
        condition("bridge three phases",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{1,2},{3,5},{6,7},{8,10},{12,16}},new int[]{4,8}),new int[][]{{1,2},{3,10},{12,16}}));
        condition("empty original rows",Arrays.deepEquals(IntervalInsert.insert(new int[0][],new int[]{1,1}),new int[][]{{1,1}}));
        condition("insert before",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{3,4}},new int[]{0,1}),new int[][]{{0,1},{3,4}}));
        condition("insert after",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{0,1}},new int[]{3,4}),new int[][]{{0,1},{3,4}}));
        condition("closed endpoint contact",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{1,2},{4,5}},new int[]{2,4}),new int[][]{{1,5}}));
        int[][] rows={{1,2},{6,8}};int[] added={3,4};int[][] output=IntervalInsert.insert(rows,added);
        condition("inputs preserved",Arrays.deepEquals(rows,new int[][]{{1,2},{6,8}})&&Arrays.equals(added,new int[]{3,4}));
        output[0][1]=99;output[1][1]=100;output[2][1]=101;
        condition("all result rows owned",Arrays.deepEquals(rows,new int[][]{{1,2},{6,8}})&&Arrays.equals(added,new int[]{3,4}));
        condition("canonical sorted guard",rejected(new int[][]{{3,4},{0,1}},new int[]{6,7})&&rejected(new int[][]{{0,2},{2,3}},new int[]{6,7}));
        condition("shape and ordered new interval",rejected(new int[][]{{0}},new int[]{2,3})&&rejected(new int[0][],new int[]{3,2}));
        condition("extreme endpoints",Arrays.deepEquals(IntervalInsert.insert(new int[][]{{Integer.MIN_VALUE,0}},new int[]{0,Integer.MAX_VALUE}),new int[][]{{Integer.MIN_VALUE,Integer.MAX_VALUE}}));
        int[][] invalid={{3,4},{0,1}};int[] fresh={2,5};boolean bad=rejected(invalid,fresh);
        condition("invalid preflight before writes",bad&&Arrays.deepEquals(invalid,new int[][]{{3,4},{0,1}})&&Arrays.equals(fresh,new int[]{2,5}));
        if(NAMES.size()!=12||NAMES.stream().distinct().count()!=12)throw new AssertionError();
        System.out.println("{\"named_Java_conditions\":"+NAMES.size()+",\"names\":[\""+String.join("\",\"",NAMES)+"\"]}");
    }
}
