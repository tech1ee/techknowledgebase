import java.util.HashSet;
import java.util.Set;

public final class ProblemSolving {
    public static int longestUniqueUnits(String text) {
        Set<Character> seen = new HashSet<>();
        int left = 0;
        int best = 0;
        for (int right = 0; right < text.length(); right++) {
            while (seen.contains(text.charAt(right))) {
                seen.remove(text.charAt(left++));
            }
            seen.add(text.charAt(right));
            best = Math.max(best, right - left + 1);
        }
        return best;
    }

    public static int longestUniqueCodePoints(String text) {
        int[] points = text.codePoints().toArray();
        Set<Integer> seen = new HashSet<>();
        int left = 0;
        int best = 0;
        for (int right = 0; right < points.length; right++) {
            while (seen.contains(points[right])) {
                seen.remove(points[left++]);
            }
            seen.add(points[right]);
            best = Math.max(best, right - left + 1);
        }
        return best;
    }

    public static void main(String[] args) {
        String[] samples = {"", "a", "aaaa", "abcd", "abcabcbb", "abba",
                            "tmmzuxt", "😀a😀", "e\u0301e\u0301", "ée\u0301"};
        int[] expected = {0, 1, 1, 4, 3, 2, 5, 2, 2, 3};
        int checks = 0;
        for (int i = 0; i < samples.length; i++) {
            require(longestUniqueCodePoints(samples[i]) == expected[i]);
            checks++;
        }
        require(longestUniqueUnits("😀a😀") == 3); checks++;
        require(longestUniqueUnits("abba") == 2); checks++;
        require("😀a😀".length() == 5); checks++;
        require("😀a😀".codePointCount(0, "😀a😀".length()) == 3); checks++;
        System.out.println("{\"named_Java_conditions\":" + checks + "}");
    }

    private static void require(boolean condition) {
        if (!condition) throw new AssertionError();
    }
}
