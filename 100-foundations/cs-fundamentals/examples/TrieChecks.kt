package tries
fun main(){
 val names=mutableListOf<String>();fun case(name:String,body:()->Unit){check(name !in names);body();names.add(name)}
 case("empty root path differs from stored empty key"){val t=ScalarTrie();check(t.hasPrefix("") && !t.contains("") && t.countPrefix("")==0 && t.completions("").isEmpty() && t.validate()==1)}
 case("terminal flag not just path"){val t=ScalarTrie();t.insert("card");check(t.hasPrefix("car") && !t.contains("car") && t.contains("card"))}
 case("empty key insert and delete"){val t=ScalarTrie();check(t.insert("") && t.contains("") && t.completions("")==listOf(""));check(t.delete("") && !t.contains("") && t.validate()==1)}
 case("duplicate insert does not inflate cached count"){val t=ScalarTrie();check(t.insert("car") && !t.insert("car") && t.countPrefix("ca")==1);t.validate()}
 case("shared prefix exact node count"){val t=ScalarTrie();for(w in listOf("car","cat","card","care"))t.insert(w);check(t.validate()==7)}
 case("delete prefix succeeds while shared path remains"){val t=ScalarTrie();t.insert("car");t.insert("card");check(t.delete("car") && t.contains("card") && !t.contains("car") && t.validate()==5)}
 case("delete longer retains terminal shorter"){val t=ScalarTrie();t.insert("car");t.insert("card");check(t.delete("card") && t.contains("car") && t.validate()==4)}
 case("delete last prunes to root"){val t=ScalarTrie();t.insert("abc");check(t.delete("abc") && !t.hasPrefix("a") && t.validate()==1)}
 case("delete absent terminal changes nothing"){val t=ScalarTrie();t.insert("card");check(!t.delete("car") && !t.delete("cat") && t.contains("card"));t.validate()}
 case("bounded independent set oracle"){
  val words=listOf("","a","ab")
  repeat(1296){c0->var c=c0;val t=ScalarTrie();val expected=mutableSetOf<String>();repeat(4){val op=c%6;c/=6;val w=words[op%3];if(op<3)check(t.insert(w)==expected.add(w))else check(t.delete(w)==expected.remove(w));t.validate();check(t.completions("")==expected.sorted());for(p in listOf("","a","ab","z"))check(t.countPrefix(p)==expected.count{it.startsWith(p)})}}
 }
 case("completion limit and scalar order"){val t=ScalarTrie();for(w in listOf("😀","\uE000","car","card"))t.insert(w);check(t.completions("")==listOf("car","card","\uE000","😀"));check(t.completions("car",1)==listOf("car"));check(t.completions("",0).isEmpty())}
 case("negative completion limit rejected"){check(runCatching{ScalarTrie().completions("",-1)}.exceptionOrNull()is IllegalArgumentException)}
 case("case sensitive raw keys"){val t=ScalarTrie();t.insert("Car");check(t.contains("Car") && !t.contains("car"))}
 case("canonical forms remain distinct"){val t=ScalarTrie();t.insert("é");check(!t.contains("e\u0301"));t.insert("e\u0301");check(t.countPrefix("")==2)}
 case("normalization explicit at caller"){val t=ScalarTrie();val n=java.text.Normalizer.normalize("e\u0301",java.text.Normalizer.Form.NFC);t.insert(n);check(t.contains("é"))}
 case("supplementary scalar wildcard"){val t=ScalarTrie();t.insert("😀");check(t.matches(".") && !t.matches(".."))}
 case("combining sequence takes two wildcard steps"){val t=ScalarTrie();t.insert("e\u0301");check(!t.matches(".") && t.matches(".."))}
 case("wildcard requires full terminal"){val t=ScalarTrie();t.insert("card");check(t.matches("c..d") && !t.matches("...") && !t.matches("d..."))}
 case("invalid surrogate rejected before mutation"){val t=ScalarTrie();check(runCatching{t.insert("a\uD800")}.exceptionOrNull()is IllegalArgumentException);check(t.validate()==1)}
 case("long word iterative core"){val t=ScalarTrie();val w="a".repeat(10000);t.insert(w);check(t.contains(w) && t.completions("")==listOf(w));check(t.delete(w) && t.validate()==1)}
 case("ASCII array domain and empty key"){val t=AsciiTrie();check(t.insert("car") && t.contains("car") && t.hasPrefix("ca") && !t.contains("ca"));check(t.insert("") && t.contains(""))}
 case("ASCII invalid word no partial prefix mutation"){val t=AsciiTrie();check(runCatching{t.insert("aA")}.exceptionOrNull()is IllegalArgumentException);check(!t.hasPrefix("a"));check(runCatching{t.insert("é")}.isFailure)}
 case("prefix suffix latest weight and empty queries"){val t=PrefixSuffixFilter(listOf("apple","ample","apple"));check(t.query("a","le")==2 && t.query("am","le")==1 && t.query("","")==2 && t.query("z","")== -1)}
 case("prefix suffix literal separator and scalar"){val t=PrefixSuffixFilter(listOf("","a#b","😀"));check(t.query("a#","b")==1 && t.query("","😀")==2 && t.query("😀","")==2)}
 case("prefix suffix independent filter oracle"){
  val words=listOf("","a","ab","ba","a#","😀a");val t=PrefixSuffixFilter(words)
  for(p in listOf("","a","b","ab","#","😀","😀a","z"))for(s in listOf("","a","b","ab","#","😀","😀a","z"))check(t.query(p,s)==words.indices.lastOrNull{words[it].startsWith(p)&&words[it].endsWith(s)}.let{it?: -1})
 }
 println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
