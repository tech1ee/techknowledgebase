import java.util.*;

/** Java 17 counterpart: fixed-capacity separate chaining; null is a valid value. */
public final class HashTableJava {
    static final class Table<K,V> {
        record Entry<K,V>(int hash,K key,V value) {}
        final List<List<Entry<K,V>>> buckets = new ArrayList<>();
        int size;
        Table(int capacity) {
            if(capacity<=0) throw new IllegalArgumentException();
            for(int i=0;i<capacity;i++) buckets.add(new ArrayList<>());
        }
        List<Entry<K,V>> bucket(K key){return buckets.get(Math.floorMod(Objects.hashCode(key),buckets.size()));}
        Entry<K,V> find(K key){int h=Objects.hashCode(key);for(var e:bucket(key))if(e.hash()==h && Objects.equals(e.key(),key))return e;return null;}
        boolean containsKey(K key){return find(key)!=null;}
        V get(K key){var e=find(key);return e==null?null:e.value();}
        V put(K key,V value){int h=Objects.hashCode(key);var b=bucket(key);for(int i=0;i<b.size();i++){var e=b.get(i);if(e.hash()==h && Objects.equals(e.key(),key)){b.set(i,new Entry<>(h,key,value));return e.value();}}b.add(new Entry<>(h,key,value));size++;return null;}
        V remove(K key){var b=bucket(key);int h=Objects.hashCode(key);for(int i=0;i<b.size();i++){var e=b.get(i);if(e.hash()==h && Objects.equals(e.key(),key)){b.remove(i);size--;return e.value();}}return null;}
    }
    static final List<String> names=new ArrayList<>();
    static void require(boolean value){if(!value)throw new AssertionError();}
    static void test(String name,Runnable body){require(!names.contains(name));body.run();names.add(name);}
    record Collision(int id){@Override public int hashCode(){return 0;}}
    static final class Key {int id;Key(int id){this.id=id;}@Override public int hashCode(){return id;}@Override public boolean equals(Object other){return other instanceof Key k && id==k.id;}}
    public static void main(String[] args){
        test("stored null membership",()->{var t=new Table<String,Integer>(4);t.put("x",null);require(t.containsKey("x") && t.get("x")==null && !t.containsKey("y"));});
        test("null key",()->{var t=new Table<String,Integer>(4);t.put(null,0);require(t.get(null)==0 && t.containsKey(null));});
        test("collision identity",()->{var t=new Table<Collision,Integer>(2);for(int i=0;i<20;i++)t.put(new Collision(i),i);require(t.size==20);for(int i=0;i<20;i++)require(t.get(new Collision(i))==i);});
        test("update keeps size",()->{var t=new Table<Integer,Integer>(2);t.put(1,3);require(t.put(1,4)==3 && t.size==1);});
        test("remove preserves collision neighbor",()->{var t=new Table<Collision,Integer>(2);t.put(new Collision(0),0);t.put(new Collision(1),1);require(t.remove(new Collision(0))==0 && t.get(new Collision(1))==1 && t.size==1);});
        test("remove null presence",()->{var t=new Table<Integer,Integer>(2);t.put(1,null);require(t.remove(1)==null && !t.containsKey(1));});
        test("negative minimum hash",()->{var t=new Table<Integer,Integer>(4);t.put(Integer.MIN_VALUE,7);require(t.get(Integer.MIN_VALUE)==7 && Math.abs(Integer.MIN_VALUE)<0);});
        test("invalid capacity",()->{try{new Table<>(0);throw new AssertionError();}catch(IllegalArgumentException expected){}});
        test("bounded independent map oracle",()->{for(int code0=0;code0<6561;code0++){int code=code0;var t=new Table<Integer,Integer>(2);var m=new HashMap<Integer,Integer>();for(int step=0;step<4;step++){int op=code%9,key=op%3-1;Integer value=step%2==0?null:step;switch(op/3){case 0->require(Objects.equals(t.put(key,value),m.put(key,value)));case 1->require(Objects.equals(t.remove(key),m.remove(key)));default->require(Objects.equals(t.get(key),m.get(key)));}code/=9;require(t.size==m.size());for(int k=-1;k<=1;k++)require(t.containsKey(k)==m.containsKey(k) && Objects.equals(t.get(k),m.get(k)));}}});
        test("different strings same hash",()->{require("Aa".hashCode()=="BB".hashCode());var m=new HashMap<String,Integer>();m.put("Aa",1);m.put("BB",2);require(m.size()==2);});
        test("getOrDefault retains present null",()->{var m=new HashMap<String,Integer>();m.put("x",null);require(m.getOrDefault("x",7)==null && m.getOrDefault("y",7)==7);});
        test("computeIfAbsent treats null as missing",()->{var m=new HashMap<String,Integer>();m.put("x",null);require(m.computeIfAbsent("x",k->7)==7);require(m.computeIfAbsent("y",k->null)==null && !m.containsKey("y"));});
        test("unboxing null fails",()->{var m=new HashMap<String,Integer>();m.put("x",null);try{int ignored=m.get("x");throw new AssertionError(ignored);}catch(NullPointerException expected){}});
        test("mutable key violates lookup contract",()->{var k=new Key(0);var m=new HashMap<Key,String>();m.put(k,"saved");k.id=1;require(m.get(k)==null && m.size()==1);k.id=0;require(m.get(k).equals("saved"));});
        test("insertion order",()->{var m=new LinkedHashMap<Integer,String>();m.put(2,"b");m.put(1,"a");m.get(2);require(new ArrayList<>(m.keySet()).equals(List.of(2,1)));});
        test("access order",()->{var m=new LinkedHashMap<Integer,String>(16,.75f,true);m.put(2,"b");m.put(1,"a");m.get(2);require(new ArrayList<>(m.keySet()).equals(List.of(1,2)));});
        test("sorted order",()->{var m=new TreeMap<Integer,String>();m.put(2,"b");m.put(1,"a");require(new ArrayList<>(m.keySet()).equals(List.of(1,2)));});
        test("natural ordering rejects null",()->{try{new TreeMap<Integer,String>().put(null,"x");throw new AssertionError();}catch(NullPointerException expected){}});
        test("comparator can allow null",()->{var m=new TreeMap<Integer,String>(Comparator.nullsFirst(Comparator.naturalOrder()));m.put(null,"x");require(m.containsKey(null));});
        System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(s->"\""+s+"\"").toList())+"]}");
    }
}
