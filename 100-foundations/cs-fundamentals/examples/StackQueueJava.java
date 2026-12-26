import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.Deque;
import java.util.NoSuchElementException;
import java.util.Stack;
import java.util.concurrent.ArrayBlockingQueue;

public final class StackQueueJava {
    public static boolean balanced(String text) {
        Deque<Character> stack = new ArrayDeque<>();
        for (char symbol : text.toCharArray()) {
            if (symbol=='(' || symbol=='[' || symbol=='{') stack.addLast(symbol);
            else if (symbol==')' || symbol==']' || symbol=='}') {
                char expected = symbol==')' ? '(' : symbol==']' ? '[' : '{';
                if (stack.isEmpty() || stack.removeLast().charValue()!=expected) return false;
            } else return false;
        }
        return stack.isEmpty();
    }
    public static final class MinStack {
        private final Deque<Integer> values = new ArrayDeque<>();
        private final Deque<Integer> minima = new ArrayDeque<>();
        public void push(int value) { values.addLast(value); if(minima.isEmpty() || value<=minima.getLast())minima.addLast(value); }
        public int pop() { int value=values.removeLast(); if(value==minima.getLast())minima.removeLast(); return value; }
        public int minimum() { return minima.getLast(); }
    }
    public static final class TwoStackQueue {
        private final Deque<Integer> incoming = new ArrayDeque<>(), outgoing = new ArrayDeque<>();
        public void add(int value) { incoming.addLast(value); }
        private void transfer() { if(outgoing.isEmpty())while(!incoming.isEmpty())outgoing.addLast(incoming.removeLast()); }
        public int remove() { transfer(); return outgoing.removeLast(); }
        public int peek() { transfer(); return outgoing.getLast(); }
    }
    public static int[] nextGreaterIndices(int[] values) {
        int[] answer = new int[values.length]; Arrays.fill(answer,-1);
        Deque<Integer> stack = new ArrayDeque<>();
        for(int i=0;i<values.length;i++) {
            while(!stack.isEmpty() && values[stack.getLast()]<values[i])answer[stack.removeLast()]=i;
            stack.addLast(i);
        }
        return answer;
    }
    public static int[] dailyTemperatures(int[] values) {
        int[] answer=nextGreaterIndices(values);
        for(int i=0;i<answer.length;i++)answer[i]=answer[i]==-1 ? 0 : answer[i]-i;
        return answer;
    }
    private static long completedArea(int[] heights, Deque<Integer> stack, int right) {
        long height=heights[stack.removeLast()];
        long left=stack.isEmpty() ? -1L : stack.getLast();
        return height*(right-left-1L);
    }
    public static long largestRectangle(int[] heights) {
        for(int height:heights)if(height<0)throw new IllegalArgumentException();
        Deque<Integer> stack=new ArrayDeque<>(); long best=0;
        for(int right=0;right<heights.length;right++) {
            while(!stack.isEmpty() && heights[stack.getLast()]>heights[right])
                best=Math.max(best,completedArea(heights,stack,right));
            stack.addLast(right);
        }
        while(!stack.isEmpty())best=Math.max(best,completedArea(heights,stack,heights.length));
        return best;
    }
    private static void verify(boolean value) { if(!value)throw new AssertionError(); }
    public static void main(String[] args) {
        int checks=0;
        Deque<Integer> stack=new ArrayDeque<>(); stack.push(1);stack.push(2);stack.push(3);
        verify(stack.pop()==3 && stack.peek()==2); checks++;
        Deque<Integer> queue=new ArrayDeque<>();queue.offerLast(1);queue.offerLast(2);queue.offerLast(3);
        verify(queue.pollFirst()==1 && queue.peekFirst()==2); checks++;
        verify(new ArrayDeque<Integer>().peek()==null); checks++;
        boolean refused=false; try{new ArrayDeque<Integer>().removeFirst();}catch(NoSuchElementException expected){refused=true;}
        verify(refused); checks++;
        refused=false; try{new ArrayDeque<Integer>().addLast(null);}catch(NullPointerException expected){refused=true;}
        verify(refused); checks++;
        verify(!Stack.class.isAnnotationPresent(Deprecated.class)); checks++;
        verify(balanced("{[]}") && balanced("")); checks++;
        verify(!balanced("([)]") && !balanced("x()")); checks++;
        MinStack minimum=new MinStack();for(int v:new int[]{2,1,1})minimum.push(v);
        verify(minimum.pop()==1 && minimum.minimum()==1); checks++;
        verify(minimum.pop()==1 && minimum.minimum()==2); checks++;
        minimum.pop(); refused=false;try{minimum.minimum();}catch(NoSuchElementException expected){refused=true;}
        verify(refused);checks++;
        TwoStackQueue converted=new TwoStackQueue();converted.add(1);converted.add(2);converted.add(3);
        verify(converted.remove()==1);checks++;
        converted.add(4);verify(converted.peek()==2 && converted.remove()==2 && converted.remove()==3 && converted.remove()==4);checks++;
        refused=false;try{converted.remove();}catch(NoSuchElementException expected){refused=true;}verify(refused);checks++;
        verify(Arrays.equals(nextGreaterIndices(new int[]{4,5,2,10,8}),new int[]{1,3,3,-1,-1}));checks++;
        verify(Arrays.equals(nextGreaterIndices(new int[]{-2,-1}),new int[]{1,-1}));checks++;
        verify(Arrays.equals(dailyTemperatures(new int[]{73,74,75,71,69,72,76,73}),new int[]{1,1,4,2,1,1,0,0}));checks++;
        verify(largestRectangle(new int[]{2,1,5,6,2,3})==10L);checks++;
        verify(largestRectangle(new int[]{Integer.MAX_VALUE,Integer.MAX_VALUE})==4294967294L);checks++;
        verify(largestRectangle(new int[0])==0L);checks++;
        ArrayBlockingQueue<Integer> bounded=new ArrayBlockingQueue<>(2);
        verify(bounded.offer(1) && bounded.offer(2) && !bounded.offer(3));checks++;
        verify(bounded.remove()==1 && bounded.remove()==2);checks++;
        System.out.println("{\"named_Java_conditions\":"+checks+"}");
    }
}
