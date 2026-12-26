package example.bluetooth;

import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothSocket;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Blocking worker-thread lesson for a specifically selected SPP peer. */
public final class RfcommLineClient implements AutoCloseable {
    private static final UUID SPP=UUID.fromString("00001101-0000-1000-8000-00805f9b34fb");
    private final BluetoothSocket socket;
    public RfcommLineClient(BluetoothDevice ownedPeer)throws IOException {
        socket=ownedPeer.createRfcommSocketToServiceRecord(SPP);
    }
    public void connect()throws IOException { socket.connect(); }
    public void sendAsciiLine(String command)throws IOException {
        if(command.length()>128 || command.indexOf('\n')>=0 || command.indexOf('\r')>=0 ||
            !StandardCharsets.US_ASCII.newEncoder().canEncode(command))throw new IllegalArgumentException("invalid line");
        socket.getOutputStream().write((command+"\n").getBytes(StandardCharsets.US_ASCII));
    }
    public String readAsciiLine()throws IOException {
        InputStream input=socket.getInputStream();StringBuilder line=new StringBuilder();
        while(true){
            int value=input.read();
            if(value<0)throw new IOException("peer closed before a complete reply line");
            if(value=='\n')return line.toString();
            if(value>127 || line.length()>=128)throw new IOException("reply outside declared line format");
            line.append((char)value);
        }
    }
    @Override public void close()throws IOException { socket.close(); }
}
