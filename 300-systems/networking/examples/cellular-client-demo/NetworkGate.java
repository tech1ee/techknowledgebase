package example.cellular;
import java.util.Objects;

/** Serialized callback policy,not a radio,reachability or backend simulator. */
public final class NetworkGate<T> {
    public static final class Lease<T> {
        public final T network;
        private final Object owner;
        private final long epoch;
        private Lease(T network,Object owner,long epoch) {
            this.network=network;this.owner=owner;this.epoch=epoch;
        }
    }
    private final boolean requireUnmetered;
    private final Object owner=new Object();
    private T current;
    private boolean eligible;
    private long epoch;
    public NetworkGate(boolean requireUnmetered){this.requireUnmetered=requireUnmetered;}
    public void available(T network){
        Objects.requireNonNull(network);
        if (!network.equals(current)){current=network;eligible=false;epoch++;}
    }
    public void capabilities(T network,boolean internet,boolean validated,boolean unmetered){
        if (!Objects.equals(network,current) || current==null)return;
        boolean next=internet && validated && (!requireUnmetered || unmetered);
        if(next!=eligible){eligible=next;epoch++;}
    }
    public void lost(T network){
        if(current!=null && current.equals(network)){current=null;eligible=false;epoch++;}
    }
    public Lease<T> acquire(){return eligible?new Lease<>(current,owner,epoch):null;}
    public boolean accepts(Lease<T> lease){
        return eligible && lease!=null && lease.owner==owner && lease.epoch==epoch
            && Objects.equals(current,lease.network);
    }
    public void close(){current=null;eligible=false;epoch++;}
}
