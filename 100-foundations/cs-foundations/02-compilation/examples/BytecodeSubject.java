public class BytecodeSubject {
    public static int score(int a, int b, int c) { return a + b * c; }
    public static int constant() { return 2 + 3 * 4; }
    public static int choose(boolean preferred) { return preferred ? 20 : 5; }
    public static String greet(String name) { return "Hello, " + name; }
}
