import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedList;
import java.util.List;
import java.util.ListIterator;
import java.util.NoSuchElementException;

public final class LinkedListJava<T> {
    private static final class Node<T> {
        final T value;
        Node<T> next;
        Node(T value) { this.value = value; }
    }
    private Node<T> head, tail;
    private int size;
    public int size() { return size; }
    public void addFirst(T value) {
        if (size == Integer.MAX_VALUE) throw new IllegalStateException();
        Node<T> node = new Node<>(value); node.next = head; head = node;
        if (tail == null) tail = node;
        size++;
    }
    public void addLast(T value) {
        if (size == Integer.MAX_VALUE) throw new IllegalStateException();
        Node<T> node = new Node<>(value);
        if (tail == null) head = node; else tail.next = node;
        tail = node; size++;
    }
    public T removeFirst() {
        if (head == null) throw new NoSuchElementException();
        Node<T> removed = head; head = removed.next; removed.next = null; size--;
        if (head == null) tail = null;
        return removed.value;
    }
    public T get(int index) {
        if (index < 0 || index >= size) throw new IndexOutOfBoundsException();
        Node<T> current = head;
        for (int i = 0; i < index; i++) current = current.next;
        return current.value;
    }
    public void reverse() {
        Node<T> previous = null, current = head;
        tail = head;
        while (current != null) {
            Node<T> following = current.next;
            current.next = previous; previous = current; current = following;
        }
        head = previous;
    }
    public List<T> snapshot() {
        List<T> result = new ArrayList<>();
        for (Node<T> current = head; current != null; current = current.next) result.add(current.value);
        return result;
    }
    private static void check(boolean condition) { if (!condition) throw new AssertionError(); }
    public static void main(String[] args) {
        int checks = 0;
        LinkedListJava<Integer> a = new LinkedListJava<>();
        check(a.size()==0 && a.snapshot().isEmpty()); checks++;
        a.addLast(null); check(a.removeFirst()==null && a.size()==0); checks++;
        a.addLast(2); a.addFirst(1); a.addLast(3); check(a.snapshot().equals(Arrays.asList(1,2,3))); checks++;
        a.reverse(); check(a.snapshot().equals(Arrays.asList(3,2,1))); checks++;
        a.addLast(0); check(a.snapshot().equals(Arrays.asList(3,2,1,0))); checks++;
        check(a.get(2)==1); checks++;
        boolean refused=false; try { a.get(4); }catch(IndexOutOfBoundsException expected){refused=true;}
        check(refused); checks++;
        while(a.size()!=0)a.removeFirst(); a.addLast(9); check(a.removeFirst()==9 && a.size()==0); checks++;
        refused=false; try { a.removeFirst(); }catch(NoSuchElementException expected){refused=true;}
        check(refused); checks++;
        a.reverse(); check(a.size()==0); checks++;
        LinkedList<Integer> library = new LinkedList<>(Arrays.asList(1,2,3));
        ListIterator<Integer> it = library.listIterator(1);
        check(it.next()==2); checks++;
        it.remove(); check(library.equals(Arrays.asList(1,3))); checks++;
        it.add(8); check(library.equals(Arrays.asList(1,8,3))); checks++;
        check(it.previous()==8); checks++;
        it.remove(); check(library.equals(Arrays.asList(1,3))); checks++;
        refused=false; try { it.remove(); }catch(IllegalStateException expected){refused=true;}
        check(refused); checks++;
        LinkedList<Integer> nullable = new LinkedList<>(); nullable.add(null);
        check(nullable.pollFirst()==null && nullable.isEmpty()); checks++;
        check(nullable.pollFirst()==null && nullable.isEmpty()); checks++;
        System.out.println("{\"named_Java_conditions\":"+checks+"}");
    }
}
