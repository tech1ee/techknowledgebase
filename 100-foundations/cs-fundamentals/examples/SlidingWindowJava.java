package slidingwindows;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;
import java.util.Arrays;
public final class SlidingWindowJava {
    private SlidingWindowJava() { }
    public static int[] maxSlidingWindow(int[] values, int k) {
        if (k <= 0) throw new IllegalArgumentException("positive width required");
        if (k > values.length) return new int[0];
        int[] result = new int[values.length-k+1];
        ArrayDeque<Integer> q = new ArrayDeque<>();
        for (int i=0;i<values.length;i++) {
            while (!q.isEmpty() && q.peekFirst() <= i-k) q.removeFirst();
            while (!q.isEmpty() && values[q.peekLast()] <= values[i]) q.removeLast();
            q.addLast(i);
            if (i>=k-1) result[i-k+1] = values[q.peekFirst()];
        }
        return result;
    }
    public static int lengthOfLongestSubstring(String text) {
        Map<Character,Integer> last = new HashMap<>(); int left=0,best=0;
        for (int right=0;right<text.length();right++) {
            char c=text.charAt(right); left=Math.max(left,last.getOrDefault(c,-1)+1);
            last.put(c,right); best=Math.max(best,right-left+1);
        }
        return best;
    }
    public static String minWindow(String text,String target) {
        if (target.isEmpty()) return "";
        Map<Character,Integer> need=new HashMap<>(), counts=new HashMap<>();
        for (char c:target.toCharArray()) need.put(c,need.getOrDefault(c,0)+1);
        int have=0,left=0,start=0; Integer best=null;
        for (int right=0;right<text.length();right++) {
            char c=text.charAt(right);
            if (need.containsKey(c)) { counts.put(c,counts.getOrDefault(c,0)+1); if (counts.get(c).equals(need.get(c))) have++; }
            while (have==need.size()) {
                int size=right-left+1;
                if (best==null || size<best) { best=size;start=left; }
                char old=text.charAt(left++);
                if (need.containsKey(old)) { int next=counts.get(old)-1; counts.put(old,next); if(next<need.get(old)) have--; }
            }
        }
        return best==null?"":text.substring(start,start+best);
    }
    public static void main(String[] args) {
        if(!Arrays.equals(maxSlidingWindow(new int[]{1,3,-1,-3,5,3,6,7},3),new int[]{3,3,5,5,6,7})) throw new AssertionError();
        if(lengthOfLongestSubstring("abba")!=2) throw new AssertionError();
        if(!minWindow("ADOBECODEBANC","ABC").equals("BANC")) throw new AssertionError();
        if(!minWindow("A".repeat(128),"A".repeat(128)).equals("A".repeat(128))) throw new AssertionError();
        System.out.println("4 Java sliding-window main assertions passed");
    }
}
