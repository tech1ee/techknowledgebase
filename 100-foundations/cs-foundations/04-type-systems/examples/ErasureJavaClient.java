import java.util.List;
public final class ErasureJavaClient {
    public static void main(String[] args) {
        int checks = 0;
        if (!ErasureApi.matchesText("text")) throw new AssertionError("concrete wrapper"); checks++;
        if (!ErasureApi.matchesClass(7, Integer.class)) throw new AssertionError("explicit token"); checks++;
        if (!ErasureApi.describeStrings(List.of("a")).equals("strings:1")) throw new AssertionError("JVM name1"); checks++;
        if (!ErasureApi.describeInts(List.of(1, 2)).equals("ints:2")) throw new AssertionError("JVM name2"); checks++;
        if (ErasureApi.transform(2, value -> value + 1) != 3) throw new AssertionError("ordinary inline Java call"); checks++;
        System.out.println("{\"checks\":"+checks+",\"result\":\"OK\"}");
    }
}
