public final class TypeBoundary {
    public static String maybeName(boolean present) { return present ? "Ada" : null; }
    public static void main(String[] args) {
        int checks = 0;
        String[] names = {"safe"};
        Object[] objects = names;
        if (objects != names) throw new AssertionError("same array alias"); checks++;
        try { objects[0] = Integer.valueOf(7); throw new AssertionError("unchecked store"); }
        catch (ArrayStoreException expected) { checks++; }
        if (!names[0].equals("safe")) throw new AssertionError("invalid value stored"); checks++;
        Object value = "hello";
        if (!(value instanceof String text) || text.length() != 5) throw new AssertionError("pattern"); checks++;
        System.out.println("{\"checks\":" + checks + ",\"result\":\"OK\"}");
    }
}
