public class JitDispatchLab {
    interface Operation { int apply(int value); }
    static final class AddOne implements Operation { public int apply(int value) { return value + 1; } }
    static final class SubtractOne implements Operation { public int apply(int value) { return value - 1; } }
    static int dispatch(Operation operation, int value) { return operation.apply(value); }
    private static long batch(Operation operation, int iterations) {
        long sum = 0;
        for (int i = 0; i < iterations; i++) sum += dispatch(operation, i % 31);
        return sum;
    }
    private static long expected(int iterations, int delta) {
        long sum = 0;
        for (int i = 0; i < iterations; i++) sum += i % 31 + delta;
        return sum;
    }
    public static void main(String[] args) {
        // Load BOTH implementations before profiling to avoid a late-loading-only fixture.
        Operation add = new AddOne(), subtract = new SubtractOne();
        int checks = 0;
        long first = batch(add, 30000);
        if (first != expected(30000, 1)) throw new AssertionError("add warm path"); checks++;
        int changed = dispatch(subtract, 7);
        if (changed != 6) throw new AssertionError("changed receiver result"); checks++;
        long second = batch(subtract, 30000);
        if (second != expected(30000, -1)) throw new AssertionError("subtract path"); checks++;
        long again = batch(add, 30000);
        if (again != first) throw new AssertionError("original receiver still correct"); checks++;
        if (dispatch(add, -7) != -6) throw new AssertionError("negative add"); checks++;
        if (dispatch(subtract, -7) != -8) throw new AssertionError("negative subtract"); checks++;
        System.out.println("RESULT {\"checks\":" + checks + ",\"add\":" + first + ",\"subtract\":" + second + ",\"changed\":" + changed + ",\"again\":" + again + "}");
    }
}
