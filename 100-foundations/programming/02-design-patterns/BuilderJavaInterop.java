public final class BuilderJavaInterop {
    private BuilderJavaInterop() {}

    public static void main(String[] args) {
        ClientConfig defaults = new ClientConfig();
        ClientConfig endpointOnly = new ClientConfig("https://staging.example.test");
        ClientConfig configured = new ClientConfig("https://prod.example.test", 8, 4);
        if (!defaults.getEndpoint().equals("https://api.example.test")) throw new AssertionError();
        if (endpointOnly.getTimeoutSeconds() != 5) throw new AssertionError();
        if (configured.getRetries() != 4) throw new AssertionError();
        System.out.println("Builder Java interop checks: 3");
    }
}
