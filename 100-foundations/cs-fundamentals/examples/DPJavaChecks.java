package dpstudy;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.List;

public final class DPJavaChecks {
    private DPJavaChecks() {}
    public static void main(String[] args) {
        List<String> names=new ArrayList<>();
        condition(names,"zero Fibonacci",DPJava.fibTab(0).equals(BigInteger.ZERO));
        condition(names,"one Fibonacci",DPJava.fibMemo(1).equals(BigInteger.ONE));
        boolean same=true;
        for (int n=0;n<=100;n++) same &= DPJava.fibMemo(n).equals(DPJava.fibTab(n)) && DPJava.fibTab(n).equals(DPJava.fibRolling(n));
        condition(names,"all three variants",same);
        condition(names,"beyond Long",DPJava.fibRolling(100).equals(new BigInteger("354224848179261915075")));
        condition(names,"negative index",rejects(() -> DPJava.fibMemo(-1)));
        condition(names,"index overflow",rejects(() -> DPJava.fibTab(Integer.MAX_VALUE)));
        condition(names,"empty composition",DPJava.stairs(0).equals(BigInteger.ONE));
        condition(names,"stair count",DPJava.stairs(5).equals(BigInteger.valueOf(8)));
        condition(names,"minimum coins",Integer.valueOf(2).equals(DPJava.minCoins(new int[]{1,3,4},6)));
        condition(names,"unreachable",DPJava.minCoins(new int[]{2,4},7)==null);
        condition(names,"empty selection",Integer.valueOf(0).equals(DPJava.minCoins(new int[]{},0)));
        condition(names,"zero coin rejected",rejects(() -> DPJava.minCoins(new int[]{0,1},3)));
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(s -> "\""+s+"\"").toList())+"]}");
    }
    private static void condition(List<String> names,String name,boolean value) {
        if (!value) throw new AssertionError(name);
        names.add(name);
    }
    private static boolean rejects(Runnable action) {
        try { action.run(); return false; } catch (IllegalArgumentException expected) { return true; }
    }
}
