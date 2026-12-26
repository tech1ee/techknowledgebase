package example.bluetooth;

import android.Manifest;
import android.bluetooth.*;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.util.concurrent.RejectedExecutionException;
import java.util.UUID;
import java.util.concurrent.Executor;

/** API37-only adapter. Caller selects an owned device and grants CONNECT permission.
 * No scan,pairing,radio enablement,hidden refresh or retry loop is performed.
 */
public final class AndroidGattSubscription implements AutoCloseable {
    public interface Listener {
        void ready();
        void value(byte[] snapshot);
        void failed(String reason);
    }
    private static final UUID HEART_SERVICE = UUID.fromString("0000180d-0000-1000-8000-00805f9b34fb");
    private static final UUID HEART_VALUE = UUID.fromString("00002a37-0000-1000-8000-00805f9b34fb");
    private static final UUID CCCD = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");
    private final Handler handler;
    private final Listener listener;
    private final SubscriptionFlow flow = new SubscriptionFlow();
    private BluetoothGatt gatt;
    private BluetoothGatt cleanupPending;
    private BluetoothGattCharacteristic value;
    private BluetoothGattDescriptor cccd;
    private Runnable timer;

    public AndroidGattSubscription(Handler serializedHandler, Listener listener) {
        this.handler = serializedHandler;
        this.listener = listener;
    }
    private void serialized() {
        if (Looper.myLooper() != handler.getLooper()) throw new IllegalStateException("use the owned serialized handler");
    }
    public void start(Context context, BluetoothDevice selectedDevice) {
        serialized();
        if (context.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED)
            throw new SecurityException("CONNECT permission is required before starting");
        if (cleanupPending != null) throw new IllegalStateException("retry owned close after permission recovery before restart");
        flow.start();
        long generation = flow.generation();
        long deadline = SystemClock.uptimeMillis() + 5000;
        BluetoothGattCallback callback = new BluetoothGattCallback() {
            private boolean owns(BluetoothGatt incoming) { return incoming == gatt && generation == flow.generation(); }
            @Override public void onConnectionStateChange(BluetoothGatt incoming, int status, int state) {
                if (!owns(incoming)) return;
                if (state == BluetoothProfile.STATE_CONNECTED)
                    act(flow.connected(generation, status == BluetoothGatt.GATT_SUCCESS), generation);
                else if (state == BluetoothProfile.STATE_DISCONNECTED || status != BluetoothGatt.GATT_SUCCESS)
                    act(flow.disconnected(generation), generation);
            }
            @Override public void onServicesDiscovered(BluetoothGatt incoming, int status) {
                if (!owns(incoming) || flow.phase() != SubscriptionFlow.Phase.DISCOVERING) return;
                BluetoothGattService service = incoming.getService(HEART_SERVICE);
                value = service == null ? null : service.getCharacteristic(HEART_VALUE);
                cccd = value == null ? null : value.getDescriptor(CCCD);
                boolean matching = status == BluetoothGatt.GATT_SUCCESS && value != null && cccd != null &&
                    (value.getProperties() & BluetoothGattCharacteristic.PROPERTY_NOTIFY) != 0;
                act(flow.services(generation, matching), generation);
            }
            @Override public void onDescriptorWrite(BluetoothGatt incoming, BluetoothGattDescriptor descriptor, int status) {
                if (!owns(incoming) || descriptor != cccd) return;
                boolean wasReady = flow.acceptsValue(generation);
                act(flow.cccdCompleted(generation, status == BluetoothGatt.GATT_SUCCESS), generation);
                if (!wasReady && flow.acceptsValue(generation)) {
                    stopTimer();
                    listener.ready();
                }
            }
            @Override public void onCharacteristicChanged(BluetoothGatt incoming, BluetoothGattCharacteristic characteristic, byte[] bytes) {
                if (owns(incoming) && characteristic == value && flow.acceptsValue(generation)) listener.value(bytes.clone());
            }
            @Override public void onServiceChanged(BluetoothGatt incoming) {
                if (owns(incoming)) act(flow.invalidated(generation), generation);
            }
        };
        Executor executor = command -> {
            if (!handler.post(command)) throw new RejectedExecutionException("owned handler stopped");
        };
        BluetoothGattConnectionSettings settings = new BluetoothGattConnectionSettings.Builder()
            .setTransport(BluetoothDevice.TRANSPORT_LE)
            .setAutoConnectEnabled(false)
            .setAutomaticMtuEnabled(false)
            .build();
        try {
            gatt = selectedDevice.connectGatt(settings, executor, callback);
            if (gatt == null) {
                act(flow.connected(generation, false), generation);
                return;
            }
            timer = () -> act(flow.timeout(generation), generation);
            handler.postAtTime(timer, deadline); // One exercise subscription deadline,not a production recommendation.
        } catch (RuntimeException error) {
            act(flow.connected(generation, false), generation);
            throw error;
        }
    }
    private void closeOwned() {
        BluetoothGatt owned = gatt != null ? gatt : cleanupPending;
        gatt = null; value = null; cccd = null;
        if (owned != null) {
            cleanupPending = owned; // Retain ownership if the platform denies close.
            owned.close();
            cleanupPending = null;
        }
    }
    private void act(SubscriptionFlow.Action action, long generation) {
        serialized();
        if (action == SubscriptionFlow.Action.CLOSE) {
            stopTimer();
            try { closeOwned(); }
            catch (SecurityException denied) {
                listener.failed("permission revoked;owned cleanup retained for explicit retry");
                return;
            }
            if (flow.failure() != null) listener.failed(flow.failure());
            return;
        }
        try {
            switch (action) {
                case DISCOVER -> act(flow.discoveryInitiated(generation, gatt.discoverServices()), generation);
                case ENABLE_LOCAL_NOTIFY -> act(flow.localNotification(generation, gatt.setCharacteristicNotification(value, true)), generation);
                case WRITE_CCCD -> act(flow.cccdInitiated(generation,
                    gatt.writeDescriptor(cccd, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE.clone()) == BluetoothStatusCodes.SUCCESS), generation);
                default -> { }
            }
        } catch (SecurityException denied) {
            flow.cancel();
            stopTimer();
            try { closeOwned(); }
            catch (SecurityException cleanupDenied) { denied.addSuppressed(cleanupDenied); }
            listener.failed("permission revoked;retry owned close after permission recovery if needed");
        }
    }
    private void stopTimer() { if (timer != null) handler.removeCallbacks(timer); timer = null; }
    @Override public void close() { serialized(); flow.cancel(); stopTimer(); closeOwned(); }
}
