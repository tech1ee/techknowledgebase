import java.text.Normalizer;
import java.util.*;
/** Java 17 fixed ASCII a-z trie; exact empty/duplicate/invalid policies. */
public final class TrieJava{
 static final class Trie{
  private static final class Node{final Node[] children=new Node[26];boolean terminal;}
  private final Node root=new Node();
  private static void validate(String text){Objects.requireNonNull(text);for(int i=0;i<text.length();i++)if(text.charAt(i)<'a'||text.charAt(i)>'z')throw new IllegalArgumentException("a-z only");}
  boolean insert(String word){validate(word);Node n=root;for(int i=0;i<word.length();i++){int k=word.charAt(i)-'a';if(n.children[k]==null)n.children[k]=new Node();n=n.children[k];}if(n.terminal)return false;n.terminal=true;return true;}
  private Node find(String word){validate(word);Node n=root;for(int i=0;i<word.length();i++){n=n.children[word.charAt(i)-'a'];if(n==null)return null;}return n;}
  boolean contains(String word){Node n=find(word);return n!=null&&n.terminal;}
  boolean hasPrefix(String word){return find(word)!=null;}
 }
 static final List<String> names=new ArrayList<>();
 static void check(boolean value){if(!value)throw new AssertionError();}
 static void test(String name,Runnable body){check(!names.contains(name));body.run();names.add(name);}
 public static void main(String[] args){
  test("empty key root marker",()->{var t=new Trie();check(!t.contains("")&&t.insert("")&&t.contains(""));});
  test("prefix is not terminal",()->{var t=new Trie();t.insert("card");check(t.hasPrefix("car")&&!t.contains("car")&&t.contains("card"));});
  test("duplicate insertion false",()->{var t=new Trie();check(t.insert("car")&&!t.insert("car"));});
  test("uppercase not silently normalized",()->{try{new Trie().insert("Car");throw new AssertionError();}catch(IllegalArgumentException expected){}});
  test("whole input validation prevents partial path",()->{var t=new Trie();try{t.insert("aA");throw new AssertionError();}catch(IllegalArgumentException expected){}check(!t.hasPrefix("a"));});
  test("Unicode excluded by ASCII domain",()->{try{new Trie().insert("é");throw new AssertionError();}catch(IllegalArgumentException expected){}});
  test("empty prefix structural path",()->check(new Trie().hasPrefix("")));
  test("long word iterative",()->{var t=new Trie();String word="a".repeat(10000);check(t.insert(word)&&t.contains(word));});
  test("UTF16 units versus scalar count",()->{String s="😀";check(s.length()==2&&s.codePointCount(0,s.length())==1&&s.codePoints().toArray()[0]==0x1F600);});
  test("normalization explicitly changes key representation",()->check(Normalizer.normalize("e\u0301",Normalizer.Form.NFC).equals("é")));
  test("UTF16 order differs from codepoint order",()->{check("😀".compareTo("\uE000")<0);check(0x1F600>0xE000);});
  System.out.println("{\"named_Java_conditions\":"+names.size()+",\"names\":["+String.join(",",names.stream().map(s->"\""+s+"\"").toList())+"]}");
 }
}
