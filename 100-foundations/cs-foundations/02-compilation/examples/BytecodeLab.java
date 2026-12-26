import java.nio.file.Files;
import java.nio.file.Path;

public class BytecodeLab {
    private static int checks = 0;
    private static void check(boolean condition, String label) {
        if (!condition) throw new AssertionError(label);
        checks++;
    }
    static class Tracker { static int initializations = 0; }
    static class Deferred {
        static { Tracker.initializations++; }
        static int value = 7;
    }
    static class OwnedLoader extends ClassLoader {
        Class<?> define(byte[] data) { return defineClass(null, data, 0, data.length); }
    }
    private static int divide(int denominator) { return 10 / denominator; }
    public static void main(String[] args) throws Exception {
        if (args.length == 2 && args[0].equals("load")) {
            // Used only by isolated corrupt-class children; let the JVM refuse it.
            Class<?> loaded = new OwnedLoader().define(Files.readAllBytes(Path.of(args[1])));
            loaded.getDeclaredMethod("score", int.class, int.class, int.class).invoke(null, 2, 3, 4);
            throw new AssertionError("corrupted class unexpectedly accepted");
        }
        check(BytecodeSubject.score(2, 3, 4) == 14, "operand precedence");
        check(BytecodeSubject.constant() == 14, "javac constant expression");
        check(BytecodeSubject.choose(true) == 20, "true branch");
        check(BytecodeSubject.choose(false) == 5, "false branch");
        check(BytecodeSubject.greet("Ada").equals("Hello, Ada"), "string concatenation");
        int maximum = Integer.MAX_VALUE;
        check(maximum + 1 == Integer.MIN_VALUE, "JVM integer addition wraps");
        try { int[] values = {1}; int ignored = values[1]; throw new AssertionError(ignored); }
        catch (ArrayIndexOutOfBoundsException expected) { checks++; }
        try { int ignored = divide(0); throw new AssertionError(ignored); }
        catch (ArithmeticException expected) { checks++; }
        ClassLoader parent = BytecodeLab.class.getClassLoader();
        Class<?> deferred = Class.forName("BytecodeLab$Deferred", false, parent);
        check(Tracker.initializations == 0, "loading without initialization");
        check(Class.forName("BytecodeLab$Deferred", true, parent) == deferred, "initialization uses same loaded class");
        check(Tracker.initializations == 1, "static initialization ran once");
        Class.forName("BytecodeLab$Deferred", true, parent);
        check(Tracker.initializations == 1, "repeated initialized lookup does not rerun initializer");
        byte[] bytes = Files.readAllBytes(Path.of(args[0]));
        Class<?> first = new OwnedLoader().define(bytes);
        Class<?> second = new OwnedLoader().define(bytes);
        check(first.getName().equals(second.getName()), "same binary class name");
        check(first != second, "different defining loaders imply different class identities");
        Object instance = first.getConstructor().newInstance();
        try { second.cast(instance); throw new AssertionError("cross-loader cast accepted"); }
        catch (ClassCastException expected) { checks++; }
        check(first.getDeclaredMethod("score", int.class, int.class, int.class).invoke(null, 2, 3, 4).equals(14),
              "independently defined class executes valid code");
        System.out.println("{\"checks\":" + checks + ",\"result\":\"OK\"}");
    }
}
