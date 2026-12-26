package monotonicstacks;

import java.util.ArrayDeque;

public final class MonotonicWater {
    private MonotonicWater() { }

    public static long trap(int[] heights) {
        for (int height : heights) {
            if (height < 0) throw new IllegalArgumentException("nonnegative heights required");
        }
        ArrayDeque<Integer> stack = new ArrayDeque<>();
        long water = 0;
        for (int right = 0; right < heights.length; right++) {
            while (!stack.isEmpty() && heights[stack.peekLast()] < heights[right]) {
                int bottom = stack.removeLast();
                if (stack.isEmpty()) break;
                int left = stack.peekLast();
                long width = (long) right - left - 1;
                long depth = (long) Math.min(heights[left], heights[right]) - heights[bottom];
                water += width * depth;
            }
            stack.addLast(right);
        }
        return water;
    }

    public static void main(String[] args) {
        if (trap(new int[]{0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1}) != 6L) {
            throw new AssertionError();
        }
        if (trap(new int[]{Integer.MAX_VALUE, 0, 0, Integer.MAX_VALUE}) != 4294967294L) {
            throw new AssertionError();
        }
        if (trap(new int[0]) != 0L) throw new AssertionError();
        boolean rejected = false;
        try { trap(new int[]{-1}); }
        catch (IllegalArgumentException error) { rejected = true; }
        if (!rejected) throw new AssertionError();
        System.out.println("4 Java monotonic-water main assertions passed");
    }
}
