import java.util.Arrays;

public final class ArrayStringJava {
    public static boolean palindromeUnits(String text) {
        int left = 0, right = text.length() - 1;
        while (left < right) if (text.charAt(left++) != text.charAt(right--)) return false;
        return true;
    }
    public static int compactSorted(int[] values) {
        for (int i = 1; i < values.length; i++)
            if (values[i-1] > values[i]) throw new IllegalArgumentException("sorted input required");
        int write = 0;
        for (int value : values)
            if (write == 0 || value != values[write-1]) values[write++] = value;
        return write;
    }
    public static int minLengthAtLeast(int[] values, long target) {
        if (target <= 0) throw new IllegalArgumentException("positive target required");
        for (int value : values) if (value < 0) throw new IllegalArgumentException("nonnegative values required");
        int left = 0, best = 0;
        long total = 0;
        for (int right = 0; right < values.length; right++) {
            total += values[right];
            while (total >= target) {
                int length = right - left + 1;
                best = best == 0 ? length : Math.min(best, length);
                total -= values[left++];
            }
        }
        return best;
    }
    private static void verify(boolean condition) { if (!condition) throw new AssertionError(); }
    public static void main(String[] args) {
        int checks = 0;
        String literal = "hello", equalLiteral = "hel" + "lo", copied = new String(literal);
        verify(literal == equalLiteral); checks++;
        verify(literal != copied && literal.equals(copied)); checks++;
        verify(copied.intern() == literal); checks++;
        verify(palindromeUnits("racecar") && palindromeUnits("")); checks++;
        verify(!palindromeUnits("😀a😀")); checks++;
        int[] values = {1,1,2,2,3}; int n = compactSorted(values);
        verify(n == 3 && values.length == 5 && Arrays.equals(Arrays.copyOf(values,n),new int[]{1,2,3})); checks++;
        verify(compactSorted(new int[0]) == 0); checks++;
        verify(minLengthAtLeast(new int[]{2,3,1,2,4,3},7) == 2); checks++;
        verify(minLengthAtLeast(new int[]{Integer.MAX_VALUE,Integer.MAX_VALUE},4294967294L) == 2); checks++;
        verify(minLengthAtLeast(new int[0],1) == 0); checks++;
        boolean refused = false;
        try { minLengthAtLeast(new int[]{4,-3,2},3); } catch (IllegalArgumentException expected) { refused = true; }
        verify(refused); checks++;
        StringBuilder builder = new StringBuilder(); for(char c : new char[]{'a','b','c'}) builder.append(c);
        verify(builder.toString().equals("abc")); checks++;
        System.out.println("{\"named_Java_conditions\":"+checks+"}");
    }
}
