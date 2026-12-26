package example.cellular;
public final class NetworkGateCheck {
    private static int checks;
    private static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    public static void main(String[] args){
        NetworkGate<String> gate=new NetworkGate<>(true);
        check(gate.acquire()==null);
        gate.available("cell-A");check(gate.acquire()==null);
        gate.capabilities("cell-A",true,false,true);check(gate.acquire()==null);
        gate.capabilities("cell-A",false,true,true);check(gate.acquire()==null);
        gate.capabilities("cell-A",true,true,false);check(gate.acquire()==null);
        gate.capabilities("cell-A",true,true,true);
        NetworkGate.Lease<String> a=gate.acquire();check(a!=null);check(gate.accepts(a));
        gate.available(new String("cell-A"));check(gate.accepts(a));
        gate.capabilities("cell-A",true,true,true);check(gate.accepts(a));
        gate.capabilities("other",false,false,false);check(gate.accepts(a));
        gate.available("wifi-B");check(!gate.accepts(a));check(gate.acquire()==null);
        gate.capabilities("wifi-B",true,true,true);NetworkGate.Lease<String> b=gate.acquire();check(gate.accepts(b));
        gate.lost("cell-A");check(gate.accepts(b));
        gate.capabilities("cell-A",true,true,true);check(gate.accepts(b));
        gate.capabilities("wifi-B",true,true,false);check(!gate.accepts(b));check(gate.acquire()==null);
        gate.capabilities("wifi-B",true,true,true);check(!gate.accepts(b));
        NetworkGate.Lease<String> c=gate.acquire();check(gate.accepts(c));
        gate.lost("wifi-B");check(!gate.accepts(c));check(gate.acquire()==null);
        gate.available("wifi-B");gate.capabilities("wifi-B",true,true,true);check(!gate.accepts(c));
        gate.close();check(gate.acquire()==null);
        NetworkGate<String> interactive=new NetworkGate<>(false);interactive.available("cell");
        interactive.capabilities("cell",true,true,false);check(interactive.acquire()!=null);
        check(!interactive.accepts(a));check(!interactive.accepts(null));
        boolean refused=false;try{interactive.available(null);}catch(NullPointerException e){refused=true;}check(refused);
        System.out.println("{\"checks\":"+checks+",\"result\":\"OK\"}");
    }
}
