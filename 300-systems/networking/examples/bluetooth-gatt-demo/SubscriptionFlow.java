package example.bluetooth;

/** Pure control state shared by the Android adapter and offline event tests. */
public final class SubscriptionFlow {
    public enum Phase { IDLE, CONNECTING, DISCOVERING, LOCAL_NOTIFY, SUBSCRIBING, READY, FAILED, CLOSED }
    public enum Action { NONE, CONNECT, DISCOVER, ENABLE_LOCAL_NOTIFY, WRITE_CCCD, CLOSE }
    private long generation;
    private Phase phase = Phase.IDLE;
    private boolean cccdAccepted;
    private String failure;
    public long generation() { return generation; }
    public Phase phase() { return phase; }
    public String failure() { return failure; }
    private boolean at(long event, Phase expected) { return event == generation && phase == expected; }
    private boolean active(long event) {
        return event == generation && phase != Phase.IDLE && phase != Phase.CLOSED && phase != Phase.FAILED;
    }
    private Action fail(String reason) { phase = Phase.FAILED; failure = reason; return Action.CLOSE; }
    public Action start() {
        if (phase != Phase.IDLE && phase != Phase.CLOSED && phase != Phase.FAILED)
            throw new IllegalStateException("a flow already owns the operation");
        generation++;
        cccdAccepted = false;
        failure = null;
        phase = Phase.CONNECTING;
        return Action.CONNECT;
    }
    public Action connected(long event, boolean success) {
        if (!at(event, Phase.CONNECTING)) return Action.NONE;
        if (!success) return fail("connection failed");
        phase = Phase.DISCOVERING;
        return Action.DISCOVER;
    }
    public Action discoveryInitiated(long event, boolean accepted) {
        if (!at(event, Phase.DISCOVERING)) return Action.NONE;
        return accepted ? Action.NONE : fail("discovery initiation rejected");
    }
    public Action services(long event, boolean successAndExpectedCharacteristic) {
        if (!at(event, Phase.DISCOVERING)) return Action.NONE;
        if (!successAndExpectedCharacteristic) return fail("service discovery or expected capability failed");
        phase = Phase.LOCAL_NOTIFY;
        return Action.ENABLE_LOCAL_NOTIFY;
    }
    public Action localNotification(long event, boolean accepted) {
        if (!at(event, Phase.LOCAL_NOTIFY)) return Action.NONE;
        if (!accepted) return fail("local notification routing rejected");
        phase = Phase.SUBSCRIBING;
        return Action.WRITE_CCCD;
    }
    public Action cccdInitiated(long event, boolean accepted) {
        if (!at(event, Phase.SUBSCRIBING)) return Action.NONE;
        if (!accepted) return fail("CCCD initiation rejected");
        cccdAccepted = true;
        return Action.NONE;
    }
    public Action cccdCompleted(long event, boolean success) {
        if (!at(event, Phase.SUBSCRIBING) || !cccdAccepted) return Action.NONE;
        if (!success) return fail("CCCD completion failed");
        phase = Phase.READY;
        return Action.NONE;
    }
    public boolean acceptsValue(long event) { return at(event, Phase.READY); }
    public Action timeout(long event) {
        return active(event) && phase != Phase.READY ? fail("subscription deadline exhausted") : Action.NONE;
    }
    public Action invalidated(long event) { return active(event) ? fail("service database changed") : Action.NONE; }
    public Action disconnected(long event) { return active(event) ? fail("connection ended") : Action.NONE; }
    public Action cancel() {
        if (!active(generation)) return Action.NONE;
        phase = Phase.CLOSED;
        return Action.CLOSE;
    }
}
