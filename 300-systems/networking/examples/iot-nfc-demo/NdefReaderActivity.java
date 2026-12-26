package example.iot;

import android.app.Activity;
import android.nfc.NdefMessage;
import android.nfc.NdefRecord;
import android.nfc.NfcAdapter;
import android.nfc.NfcManager;
import android.nfc.Tag;
import android.nfc.tech.Ndef;
import android.os.Bundle;
import android.widget.TextView;
import java.util.concurrent.atomic.AtomicInteger;

/** Read the platform's discovery-time cached NDEF;never open a decoded URI. */
public final class NdefReaderActivity extends Activity implements NfcAdapter.ReaderCallback {
    private NfcAdapter adapter;
    private TextView output;
    private final AtomicInteger generation = new AtomicInteger();
    private volatile boolean resumed;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        output = new TextView(this);
        output.setText("Present an owned NDEF test tag. Decoded data is untrusted.");
        setContentView(output);
        NfcManager manager = (NfcManager) getSystemService(NFC_SERVICE);
        adapter = manager == null ? null : manager.getDefaultAdapter();
        if (adapter == null) output.setText("This device has no available NFC adapter.");
    }

    @Override public void onResume() {
        super.onResume();
        generation.incrementAndGet();
        resumed = true;
        if (adapter != null && adapter.isEnabled()) {
            adapter.enableReaderMode(this, this,
                NfcAdapter.FLAG_READER_NFC_A | NfcAdapter.FLAG_READER_NFC_B |
                NfcAdapter.FLAG_READER_NFC_F | NfcAdapter.FLAG_READER_NFC_V, null);
        } else if (adapter != null) {
            output.setText("NFC is disabled. This example does not change the system setting.");
        }
    }

    @Override public void onPause() {
        resumed = false;
        generation.incrementAndGet();
        if (adapter != null) adapter.disableReaderMode(this);
        super.onPause();
    }

    @Override public void onTagDiscovered(Tag tag) {
        if (!resumed) return;
        int observedGeneration = generation.get();
        Ndef technology = Ndef.get(tag);
        NdefMessage message = technology == null ? null : technology.getCachedNdefMessage();
        StringBuilder description = new StringBuilder();
        if (message == null) {
            description.append("No discovery-time NDEF message;this is not an identity verdict.");
        } else if (message.toByteArray().length > 8192) {
            description.append("NDEF exceeds this demonstration's display limit.");
        } else {
            for (NdefRecord record : message.getRecords()) {
                description.append("TNF=").append(record.getTnf())
                    .append(" payloadBytes=").append(record.getPayload().length).append('\n');
                // Framework toUri handles supported record forms. Its output is
                // content,not a command or proof of domain/tag ownership.
                if (record.toUri() != null) description.append("URI: ").append(record.toUri()).append('\n');
            }
        }
        String text = description.toString();
        runOnUiThread(() -> {
            if (resumed && observedGeneration == generation.get()) output.setText(text);
        });
    }
}
