package pointerpatterns;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class TwoPointerJava {
    private TwoPointerJava() { }
    public static int[] twoSum(int[] values, long target) {
        int left = 0, right = values.length - 1;
        while (left < right) {
            long sum = (long) values[left] + values[right];
            if (sum == target) return new int[] {left + 1, right + 1};
            if (sum < target) left++; else right--;
        }
        return new int[] {-1, -1};
    }
    public static List<List<Integer>> threeSum(int[] input) {
        int[] values = input.clone();
        Arrays.sort(values);
        List<List<Integer>> result = new ArrayList<>();
        for (int i = 0; i < values.length - 2; i++) {
            if (i > 0 && values[i] == values[i - 1]) continue;
            if (values[i] > 0) break;
            int left = i + 1, right = values.length - 1;
            while (left < right) {
                long sum = (long) values[i] + values[left] + values[right];
                if (sum < 0) left++;
                else if (sum > 0) right--;
                else {
                    result.add(List.of(values[i], values[left], values[right]));
                    int low = values[left], high = values[right];
                    while (left < right && values[left] == low) left++;
                    while (left < right && values[right] == high) right--;
                }
            }
        }
        return result;
    }
    public static final class Node {
        public final int value;
        public Node next;
        public Node(int value) { this.value = value; }
    }
    public static boolean hasCycle(Node head) {
        Node slow = head, fast = head;
        while (fast != null && fast.next != null) {
            slow = slow.next;
            fast = fast.next.next;
            if (slow == fast) return true;
        }
        return false;
    }
    public static void main(String[] args) {
        if (!Arrays.equals(twoSum(new int[] {2, 7, 11, 15}, 9L), new int[] {1, 2})) throw new AssertionError();
        if (!Arrays.equals(twoSum(new int[] {Integer.MAX_VALUE, Integer.MAX_VALUE}, -2L), new int[] {-1, -1})) throw new AssertionError();
        if (!threeSum(new int[] {-1, 0, 1, 2, -1, -4}).equals(List.of(List.of(-1, -1, 2), List.of(-1, 0, 1)))) throw new AssertionError();
        Node self = new Node(7); self.next = self;
        if (!hasCycle(self)) throw new AssertionError();
        if (hasCycle(new Node(7))) throw new AssertionError();
        System.out.println("5 Java two-pointer main assertions passed");
    }
}
