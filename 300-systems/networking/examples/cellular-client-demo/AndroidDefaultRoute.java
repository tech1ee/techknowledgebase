package example.cellular;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Handler;
import android.os.Looper;

/** Requires ACCESS_NETWORK_STATE. Owner constructs/calls on the given Handler.
 * No network requests,process binding,radio settings or subscriber data access.
 * Network requests also require INTERNET permission. */
public final class AndroidDefaultRoute implements AutoCloseable {
    private final ConnectivityManager manager;
    private final Handler handler;
    private final NetworkGate<Network> gate;
    private boolean registered,closed;
    private final ConnectivityManager.NetworkCallback callback=new ConnectivityManager.NetworkCallback(){
        @Override public void onAvailable(Network n){if(!closed)gate.available(n);}
        @Override public void onCapabilitiesChanged(Network n,NetworkCapabilities c){
            if(!closed)gate.capabilities(n,
                c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET),
                c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED),
                c.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED));
        }
        @Override public void onLost(Network n){if(!closed)gate.lost(n);}
    };
    public AndroidDefaultRoute(ConnectivityManager manager,Handler handler,boolean bulkUnmeteredOnly){
        if(manager==null || handler==null)throw new NullPointerException();
        this.manager=manager;this.handler=handler;this.gate=new NetworkGate<>(bulkUnmeteredOnly);
        ownerThread();
    }
    private void ownerThread(){if(Looper.myLooper()!=handler.getLooper())throw new IllegalStateException("owner Handler required");}
    public void start(){
        ownerThread();if(closed || registered)throw new IllegalStateException("already started or closed");
        manager.registerDefaultNetworkCallback(callback,handler);registered=true;
    }
    public NetworkGate.Lease<Network> acquire(){ownerThread();return closed?null:gate.acquire();}
    /** Call on owner Handler before accepting a worker's result. Does not cancel I/O. */
    public boolean accepts(NetworkGate.Lease<Network> lease){ownerThread();return !closed&&gate.accepts(lease);}
    @Override public void close(){
        ownerThread();closed=true;gate.close();
        // Keep the registered lease if unregister throws;caller may retry close.
        if(registered){manager.unregisterNetworkCallback(callback);registered=false;}
    }
}
