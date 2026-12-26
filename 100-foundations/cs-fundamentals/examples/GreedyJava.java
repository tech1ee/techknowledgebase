package greedystudy;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public final class GreedyJava {
    private GreedyJava() {}
    public record Slot(long start,long end) {
        public Slot { if(start>=end) throw new IllegalArgumentException("positive-duration activity required"); }
    }
    public static List<Integer> activities(List<Slot> slots) {
        List<Integer> order=new ArrayList<>();
        for(int i=0;i<slots.size();i++) order.add(i);
        order.sort(Comparator.comparingLong((Integer i)->slots.get(i).end())
            .thenComparingLong(i->slots.get(i).start()).thenComparingInt(i->i));
        List<Integer> result=new ArrayList<>();
        Long last=null;
        for(int i:order) {
            Slot slot=slots.get(i);
            if(last==null || slot.start()>=last) { result.add(i);last=slot.end(); }
        }
        return List.copyOf(result);
    }
}
