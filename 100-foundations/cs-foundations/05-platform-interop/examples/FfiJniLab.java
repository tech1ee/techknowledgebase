import java.nio.charset.StandardCharsets;
import java.util.Arrays;
public final class FfiJniLab {
    static { System.load(System.getProperty("ffi.library")); }
    private static native byte[] modifiedBytes(String text);
    private static native int visit(FfiJniLab callback, int count);
    private static native int worker(FfiJniLab callback);
    private volatile int calls;
    private volatile boolean fail;
    private volatile long callbackThread;
    private int onValue(int value) {
        calls++;
        callbackThread=Thread.currentThread().getId();
        if(fail) throw new IllegalStateException("callback failed");
        return value*2;
    }
    static int checks;
    static void check(String name, boolean value) {
        if(!value) throw new AssertionError(name);
        checks++;
    }
    public static void main(String[] args) {
        String text="A\u0000\uD83D\uDE00";
        byte[] modified=modifiedBytes(text);
        check("UTF16 code units",text.length()==4);
        check("standard UTF8 length",text.getBytes(StandardCharsets.UTF_8).length==6);
        check("modified UTF8 length",modified.length==9);
        check("modified zero bytes",modified[1]==(byte)0xc0 && modified[2]==(byte)0x80);
        check("modified supplementary surrogates",Arrays.equals(Arrays.copyOfRange(modified,3,9),new byte[]{(byte)0xed,(byte)0xa0,(byte)0xbd,(byte)0xed,(byte)0xb8,(byte)0x80}));
        check("ASCII copy",Arrays.equals(modifiedBytes("ok"),new byte[]{111,107}));
        check("empty string",modifiedBytes("").length==0);
        boolean nullRejected=false;
        try { modifiedBytes(null); }catch(IllegalArgumentException e){nullRejected=true;}
        check("null explicit rejection",nullRejected);
        boolean tooLong=false;
        try {modifiedBytes("x".repeat(1025));}catch(IllegalArgumentException e){tooLong=true;}
        check("string fixture bound",tooLong);
        var callback=new FfiJniLab();long caller=Thread.currentThread().getId();
        check("sync callback result",visit(callback,4)==12);
        check("sync callback count",callback.calls==4);
        check("sync callback same thread",callback.callbackThread==caller);
        callback.fail=true;boolean failure=false;
        try { visit(callback,4); }catch(IllegalStateException e){failure=e.getMessage().equals("callback failed");}
        check("pending Java exception delivered",failure);
        check("sync stops at exception",callback.calls==5);
        callback.fail=false;
        check("native worker callback result",worker(callback)==42);
        check("native worker callback count",callback.calls==6);
        check("native worker distinct attached thread",callback.callbackThread!=caller);
        callback.fail=true;failure=false;
        try {worker(callback);}catch(IllegalStateException e){failure=e.getMessage().equals("callback failed");}
        check("worker throwable delivered on caller",failure);
        check("worker exception stops work",callback.calls==7);
        callback.fail=false;
        check("later call after exceptions",visit(callback,1)==0);
        boolean rejected=false;
        try {visit(null,1);}catch(IllegalArgumentException e){rejected=true;}
        check("null sync callback refused",rejected);
        rejected=false;
        try {visit(callback,-1);}catch(IllegalArgumentException e){rejected=true;}
        check("negative count refused",rejected);
        rejected=false;
        try {visit(callback,1001);}catch(IllegalArgumentException e){rejected=true;}
        check("oversized count refused",rejected);
        rejected=false;
        try {worker(null);}catch(IllegalArgumentException e){rejected=true;}
        check("null worker callback refused",rejected);
        System.out.println("{\"Java_JNI_checks\":"+checks+"}");
    }
}
