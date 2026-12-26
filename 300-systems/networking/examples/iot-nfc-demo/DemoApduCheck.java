package example.iot;

import java.util.Arrays;
import java.util.HexFormat;

public final class DemoApduCheck {
    private static int checks;
    private static void expect(String input, String output) {
        if (!Arrays.equals(DemoApdu.answer(HexFormat.of().parseHex(input)), HexFormat.of().parseHex(output)))
            throw new AssertionError(input);
        checks++;
    }
    public static void main(String[] ignored) {
        expect("00a4040006f00102030405", "4f574e45442d44454d4f9000");
        expect("00a4040006f0010203040500", "4f574e45442d44454d4f9000");
        expect("00", "6700");
        expect("00a40400", "6700");
        expect("00a4040006f001", "6700");
        expect("00a4040006f00102030406", "6a82");
        expect("00b00400", "6d00");
        expect("00a4000006f00102030405", "6a86");
        expect("00a4040006f0010203040501", "6700");
        if (!Arrays.equals(DemoApdu.answer(null), HexFormat.of().parseHex("6700"))) throw new AssertionError();
        checks++;
        System.out.println("{\"checks\":" + checks + ",\"scope\":\"Pure Java APDU dispatch only;no Android/RF/payment execution\"}");
    }
}
