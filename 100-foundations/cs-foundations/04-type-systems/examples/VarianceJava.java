import java.util.*;
public final class VarianceJava {
    private static int checks;
    private static void verify(boolean condition, String label) {
        if (!condition) throw new AssertionError(label);
        checks++;
    }
    private static <T> void appendFrom(List<? super T> destination, List<? extends T> source) {
        for (T item : source) destination.add(item);
    }
    public static void main(String[] args) {
        List<Integer> source = new ArrayList<>(Arrays.asList(1, 2));
        List<? extends Number> producer = source;
        Number first = producer.get(0);
        verify(first.intValue() == 1, "extends read uses upper bound");
        producer.add(null);
        verify(source.size() == 3 && source.get(2) == null, "Java extends wildcard admits null into this mutable backing list");
        source.remove(2);
        List<Number> destination = new ArrayList<>(Arrays.asList(0, 0, 99));
        Collections.copy(destination, source);
        verify(destination.equals(Arrays.asList(1, 2, 99)), "Collections.copy replaces existing slots and leaves remaining tail");
        verify(destination.size() == 3, "Collections.copy does not append");
        List<Number> capacityOnly = new ArrayList<>(10);
        try {
            Collections.copy(capacityOnly, source);
            throw new AssertionError("capacity is not size");
        } catch (IndexOutOfBoundsException expected) { checks++; }
        verify(capacityOnly.isEmpty(), "reserved capacity does not create destination elements");
        List<? super Integer> consumer = destination;
        consumer.add(3);
        Object unknown = consumer.get(0);
        verify(unknown.equals(1) && destination.get(3).intValue() == 3, "super wildcard writes Integer but reads Object");
        List<Number> appended = new ArrayList<>(List.of(100));
        appendFrom(appended, source);
        verify(appended.equals(Arrays.asList(100, 1, 2)), "separately named append helper retains prefix");
        List<Number> fixedSize = Arrays.<Number>asList(0, 0);
        Collections.copy(fixedSize, source);
        verify(fixedSize.equals(Arrays.asList(1, 2)), "fixed-size destination supports replacement without supporting append");
        try {
            fixedSize.add(3);
            throw new AssertionError("fixed-size list accepted append");
        } catch (UnsupportedOperationException expected) { checks++; }
        try {
            Collections.copy(List.<Number>of(0, 0), source);
            throw new AssertionError("unmodifiable destination accepted");
        } catch (UnsupportedOperationException expected) { checks++; }
        System.out.println("{\"checks\":"+checks+",\"result\":\"OK\"}");
    }
}
