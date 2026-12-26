package example.bluetooth;

import java.util.ArrayList;
import java.util.List;
import static example.bluetooth.SubscriptionFlow.Action.*;
import static example.bluetooth.SubscriptionFlow.Phase.*;

public final class SubscriptionFlowCheck {
    private static final List<String> checks = new ArrayList<>();
    private static void check(String name, boolean ok) { if (!ok) throw new AssertionError(name); checks.add(name); }
    private static SubscriptionFlow discovery() {
        SubscriptionFlow s = new SubscriptionFlow();s.start();s.connected(s.generation(), true);return s;
    }
    private static SubscriptionFlow subscribing() {
        SubscriptionFlow s = discovery();s.services(s.generation(), true);s.localNotification(s.generation(), true);return s;
    }
    public static void main(String[] ignored) {
        SubscriptionFlow s = new SubscriptionFlow();
        check("start owns a new connection attempt", s.start() == CONNECT && s.phase() == CONNECTING);
        long first = s.generation();
        check("unconnected flow does not accept values", !s.acceptsValue(first));
        check("stale connect callback cannot advance", s.connected(first-1,true) == NONE && s.phase() == CONNECTING);
        check("connected callback starts discovery", s.connected(first,true) == DISCOVER && s.phase() == DISCOVERING);
        check("duplicate connection callback does not overlap discovery", s.connected(first,true) == NONE);
        check("discovery initiation is not completion", s.discoveryInitiated(first,true) == NONE && s.phase() == DISCOVERING);
        check("matching services request local routing", s.services(first,true) == ENABLE_LOCAL_NOTIFY);
        check("early descriptor completion cannot skip local setup", s.cccdCompleted(first,true) == NONE && s.phase() == LOCAL_NOTIFY);
        check("local notification routing requests CCCD write", s.localNotification(first,true) == WRITE_CCCD);
        check("CCCD callback before accepted initiation is ignored", s.cccdCompleted(first,true) == NONE && !s.acceptsValue(first));
        check("accepted CCCD initiation is not ready", s.cccdInitiated(first,true) == NONE && s.phase() == SUBSCRIBING);
        check("pending CCCD cannot expose measurements", !s.acceptsValue(first));
        check("successful CCCD completion becomes ready", s.cccdCompleted(first,true) == NONE && s.phase() == READY);
        check("ready current generation accepts values", s.acceptsValue(first));
        check("ready ignores old generation measurements", !s.acceptsValue(first-1));
        check("subscription timer does not terminate ready session", s.timeout(first) == NONE);
        check("database change terminates cached subscription", s.invalidated(first) == CLOSE && s.phase() == FAILED);
        check("failed session refuses measurements", !s.acceptsValue(first));
        check("repeated terminal callback has no new close action", s.disconnected(first) == NONE);
        check("restart creates new generation", s.start() == CONNECT && s.generation() != first);
        check("late old disconnect cannot close replacement", s.disconnected(first) == NONE && s.phase() == CONNECTING);
        check("cancel closes current operation once", s.cancel() == CLOSE && s.cancel() == NONE);
        check("canceled operation cannot accept connection completion", s.connected(s.generation(),true) == NONE);
        SubscriptionFlow fail = new SubscriptionFlow();fail.start();
        check("connection failure closes", fail.connected(fail.generation(),false) == CLOSE && fail.phase() == FAILED);
        fail = discovery();
        check("rejected service initiation closes", fail.discoveryInitiated(fail.generation(),false) == CLOSE);
        fail = discovery();
        check("missing capability or failed service discovery closes", fail.services(fail.generation(),false) == CLOSE);
        fail = discovery();fail.services(fail.generation(),true);
        check("local routing failure prevents CCCD operation", fail.localNotification(fail.generation(),false) == CLOSE);
        fail = subscribing();
        check("rejected CCCD initiation closes without readiness", fail.cccdInitiated(fail.generation(),false) == CLOSE && !fail.acceptsValue(fail.generation()));
        fail = subscribing();fail.cccdInitiated(fail.generation(),true);
        check("CCCD callback error closes", fail.cccdCompleted(fail.generation(),false) == CLOSE && fail.phase() == FAILED);
        fail = subscribing();
        check("deadline closes pending subscription", fail.timeout(fail.generation()) == CLOSE && fail.phase() == FAILED);
        fail = new SubscriptionFlow();fail.start();
        check("deadline includes connection phase", fail.timeout(fail.generation()) == CLOSE);
        fail = new SubscriptionFlow();fail.start();boolean overlapping=false;
        try { fail.start(); } catch (IllegalStateException expected) { overlapping=true; }
        check("second start cannot silently overlap current ownership", overlapping);
        System.out.print("{\"checks\":"+checks.size()+",\"passed\":[");
        for(int i=0;i<checks.size();i++)System.out.print((i==0?"":",")+"\""+checks.get(i)+"\"");
        System.out.println("],\"scope\":\"Pure event control;not Android or radio execution\"}");
    }
}
