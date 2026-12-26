import java.lang.management.ManagementFactory;
import java.lang.ref.Reference;
import java.lang.ref.ReferenceQueue;
import java.lang.ref.WeakReference;

// Observations under the runner's explicit local JVM flags, not a GC deadline API.
public final class GCReachabilityCheck {
    static int checks;
    static Object cache;
    static final class Node { Node next; }
    static void check(boolean ok, String description) {
        if (!ok) throw new AssertionError(description);
        checks++;
    }
    static WeakReference<Object> retain(ReferenceQueue<Object> queue) {
        Object object = new byte[1024];
        cache = object;
        return new WeakReference<>(object, queue);
    }
    static WeakReference<Node> unreachableCycle(ReferenceQueue<Node> queue) {
        Node a = new Node(), b = new Node();
        a.next = b; b.next = a;
        return new WeakReference<>(a, queue);
    }
    static boolean requestAndObserve(ReferenceQueue<?> queue, Reference<?> expected) throws Exception {
        long stop = System.nanoTime() + 3_000_000_000L;
        while (System.nanoTime() < stop) {
            System.gc();
            Reference<?> observed = queue.remove(100);
            if (observed == expected) return true;
            if (observed != null) throw new AssertionError("unexpected owned queue entry");
        }
        return false;
    }
    public static void main(String[] arguments) throws Exception {
        ReferenceQueue<Object> retainedQueue = new ReferenceQueue<>();
        WeakReference<Object> retained = retain(retainedQueue);
        System.gc();
        check(retained.get() != null, "strong cache keeps object reachable after collection request");
        check(retainedQueue.poll() == null, "strongly reachable referent not queued");
        Reference.reachabilityFence(cache);
        cache = null;
        check(requestAndObserve(retainedQueue, retained), "released cache referent observed on weak queue in this run");
        check(retained.get() == null, "weak reference cleared after observed processing");
        ReferenceQueue<Node> cycleQueue = new ReferenceQueue<>();
        WeakReference<Node> cycle = unreachableCycle(cycleQueue);
        check(requestAndObserve(cycleQueue, cycle), "unreachable strong cycle observed collected in this run");
        check(cycle.get() == null, "cycle weak reference cleared");
        String collectors = ManagementFactory.getGarbageCollectorMXBeans().stream()
            .map(bean -> bean.getName()).reduce((left, right) -> left + "," + right).orElse("none");
        System.out.println("{\"checks\":" + checks + ",\"collectors\":\"" + collectors
            + "\",\"result\":\"OK\",\"scope\":\"Observed weak processing under explicit SerialGC flags;System.gc is a request, not a language collection deadline. No native/Kotlin/other collector claim.\"}");
    }
}
