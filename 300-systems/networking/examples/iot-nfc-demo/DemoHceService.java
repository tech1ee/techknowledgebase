package example.iot;

import android.nfc.cardemulation.HostApduService;
import android.os.Bundle;

public final class DemoHceService extends HostApduService {
    @Override public byte[] processCommandApdu(byte[] command, Bundle extras) {
        return DemoApdu.answer(command);
    }
    @Override public void onDeactivated(int reason) {
        // This demonstrator retains no session or credential state.
    }
}
