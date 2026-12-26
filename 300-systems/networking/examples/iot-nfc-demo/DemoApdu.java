package example.iot;

import java.nio.charset.StandardCharsets;
import java.util.Arrays;

/** Stateless private demonstration AID;no payment,credential or secure-element claim. */
public final class DemoApdu {
    private static final byte[] AID = {(byte)0xF0, 1, 2, 3, 4, 5};
    private DemoApdu() {}
    private static byte[] status(int first, int second) {
        return new byte[] {(byte)first, (byte)second};
    }
    public static byte[] answer(byte[] command) {
        if (command == null || command.length < 4) return status(0x67, 0x00);
        if (command[0] != 0 || command[1] != (byte)0xA4) return status(0x6D, 0x00);
        if (command[2] != 4 || command[3] != 0) return status(0x6A, 0x86);
        if (command.length < 5) return status(0x67, 0x00);
        int size = command[4] & 255;
        if (command.length != 5 + size && command.length != 6 + size) return status(0x67, 0x00);
        if (command.length == 6 + size && command[command.length-1] != 0) return status(0x67, 0x00);
        if (!Arrays.equals(AID, Arrays.copyOfRange(command, 5, 5+size))) return status(0x6A, 0x82);
        byte[] text = "OWNED-DEMO".getBytes(StandardCharsets.US_ASCII);
        byte[] reply = Arrays.copyOf(text, text.length+2);
        reply[text.length] = (byte)0x90;
        return reply;
    }
}
