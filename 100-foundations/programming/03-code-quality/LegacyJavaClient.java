public class LegacyJavaClient {
    public static void main(String[] args) {
        if (!"v1".equals(KotlinFacade.version())) throw new AssertionError();
        if (!"Hello".equals(KotlinFacade.defaultPrefix)) throw new AssertionError();
        if (!"Welcome, Mina!".equals(new KotlinFacade("Welcome").greet("Mina"))) {
            throw new AssertionError();
        }
        System.out.println("Java/Kotlin interop checks passed");
    }
}
