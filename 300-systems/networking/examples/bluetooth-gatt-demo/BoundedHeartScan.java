package example.bluetooth;

import android.bluetooth.le.*;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import java.util.List;
import java.util.UUID;

/** Caller grants SCAN permission;this compiled example is not run by the audit. */
public final class BoundedHeartScan implements AutoCloseable {
    public interface Listener { void found(ScanResult result); void ended(String reason); }
    private final Handler handler;
    private final Listener listener;
    private BluetoothLeScanner scanner;
    private ScanCallback callback;
    private BluetoothLeScanner cleanupScanner;
    private ScanCallback cleanupCallback;
    private Runnable timer;
    public BoundedHeartScan(Handler handler, Listener listener) { this.handler=handler;this.listener=listener; }
    private void serialized() {
        if (Looper.myLooper()!=handler.getLooper()) throw new IllegalStateException("use the owned handler");
    }
    public void start(BluetoothLeScanner selectedScanner, long durationMillis) {
        serialized();
        if(cleanupCallback!=null)throw new IllegalStateException("retry owned stop after permission recovery before restart");
        if (callback!=null) throw new IllegalStateException("scan already active");
        if (selectedScanner==null || durationMillis<=0 || durationMillis>30000) throw new IllegalArgumentException("bounded scan inputs");
        scanner=selectedScanner;
        ScanCallback owned=new ScanCallback() {
            @Override public void onScanResult(int type, ScanResult result) {
                handler.post(() -> {
                    if(callback!=this)return;
                    finish("one matching advertisement observed");
                    listener.found(result); // A service UUID is an untrusted claim,not ownership proof.
                });
            }
            @Override public void onScanFailed(int error) {
                handler.post(() -> { if(callback==this)finish("platform scan failure code "+error); });
            }
        };
        callback=owned;
        ScanFilter filter=new ScanFilter.Builder().setServiceUuid(
            new ParcelUuid(UUID.fromString("0000180d-0000-1000-8000-00805f9b34fb"))).build();
        timer=() -> { if(callback==owned)finish("scan observation window ended"); };
        try {
            scanner.startScan(List.of(filter),new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_BALANCED).build(),owned);
            handler.postDelayed(timer,durationMillis);
        } catch(RuntimeException failure) {
            finish("scan initiation failed;check caller permission and adapter state");
            throw failure;
        }
    }
    private void finish(String reason) {
        serialized();
        ScanCallback owned=callback;BluetoothLeScanner current=scanner;
        callback=null;scanner=null;
        if(timer!=null)handler.removeCallbacks(timer);timer=null;
        if(owned==null)return;
        try { current.stopScan(owned); }
        catch(SecurityException denied) {
            cleanupScanner=current;cleanupCallback=owned;
            reason="permission revoked;owned stop retained for explicit retry";
        }
        listener.ended(reason);
    }
    @Override public void close(){
        serialized();
        if(callback!=null){finish("caller closed the scan");return;}
        if(cleanupCallback!=null){
            cleanupScanner.stopScan(cleanupCallback); // If denied again,retain both references.
            cleanupCallback=null;cleanupScanner=null;
        }
    }
}
