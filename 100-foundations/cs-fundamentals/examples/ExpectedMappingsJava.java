import java.util.HashMap;
/** Java 19+ API, executed separately on the installed JBR 21. */
public final class ExpectedMappingsJava {
    public static void main(String[] args) {
        HashMap<Integer,Integer> counts = HashMap.newHashMap(1000);
        for(int i=0;i<1000;i++) counts.put(i,i);
        if(counts.size()!=1000 || counts.get(999)!=999) throw new AssertionError();
        // Public behavior only: no reflection into capacity or resize counters.
        System.out.println("expected-mappings factory populated 1000 mappings");
    }
}
