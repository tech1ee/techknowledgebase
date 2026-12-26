package tries

internal fun scalarUnits(text:String):IntArray{
    val result=text.codePoints().toArray()
    require(result.none{it in 0xD800..0xDFFF}){"unpaired surrogate"}
    return result
}

/** Scalar-value, case-sensitive set. No implicit normalization or locale collation. */
class ScalarTrie{
    private class Node{val children=HashMap<Int,Node>();var terminal=false;var words=0}
    private val root=Node()
    private fun find(keys:IntArray):Node?{var node=root;for(key in keys)node=node.children[key]?:return null;return node}
    fun contains(word:String):Boolean=find(scalarUnits(word))?.terminal==true
    fun hasPrefix(prefix:String):Boolean=find(scalarUnits(prefix))!=null
    fun countPrefix(prefix:String):Int=find(scalarUnits(prefix))?.words?:0
    fun insert(word:String):Boolean{
        val keys=scalarUnits(word);var node=root;val path=mutableListOf(root)
        for(key in keys){node=node.children.getOrPut(key){Node()};path.add(node)}
        if(node.terminal)return false
        node.terminal=true;for(item in path)item.words++
        return true
    }
    fun delete(word:String):Boolean{
        val keys=scalarUnits(word);var node=root;val path=mutableListOf(root)
        for(key in keys){node=node.children[key]?:return false;path.add(node)}
        if(!node.terminal)return false
        node.terminal=false;for(item in path)item.words--
        for(i in keys.lastIndex downTo 0){if(path[i+1].words>0)break;path[i].children.remove(keys[i])}
        return true
    }
    fun completions(prefix:String,limit:Int=Int.MAX_VALUE):List<String>{
        require(limit>=0);val keys=scalarUnits(prefix);val start=find(keys)?:return emptyList()
        if(limit==0)return emptyList()
        class Frame(val node:Node,val restoreLength:Int){val children=node.children.keys.sorted().iterator();var entered=false}
        val text=StringBuilder(prefix);val output=mutableListOf<String>();val stack=ArrayDeque<Frame>()
        stack.addLast(Frame(start,text.length))
        while(stack.isNotEmpty()){
            val frame=stack.last()
            if(!frame.entered){frame.entered=true;if(frame.node.terminal){output.add(text.toString());if(output.size>=limit)break}}
            if(frame.children.hasNext()){
                val key=frame.children.next();val oldLength=text.length;text.appendCodePoint(key)
                stack.addLast(Frame(checkNotNull(frame.node.children[key]),oldLength))
            }else{stack.removeLast();text.setLength(frame.restoreLength)}
        }
        return output
    }
    /** Dot matches exactly one scalar, not a regular expression or grapheme. */
    fun matches(pattern:String):Boolean{
        val keys=scalarUnits(pattern);val stack=ArrayDeque<Pair<Node,Int>>();stack.addLast(root to 0)
        while(stack.isNotEmpty()){
            val (node,index)=stack.removeLast()
            if(index==keys.size){if(node.terminal)return true;continue}
            if(keys[index]==46)for(child in node.children.values)stack.addLast(child to index+1)
            else node.children[keys[index]]?.let{stack.addLast(it to index+1)}
        }
        return false
    }
    fun validate():Int{
        val seen=java.util.Collections.newSetFromMap(java.util.IdentityHashMap<Node,Boolean>())
        val totals=java.util.IdentityHashMap<Node,Int>();val stack=ArrayDeque<Pair<Node,Boolean>>();stack.addLast(root to false)
        while(stack.isNotEmpty()){
            val (node,done)=stack.removeLast()
            if(!done){check(seen.add(node));stack.addLast(node to true);for(child in node.children.values)stack.addLast(child to false)}
            else{val total=(if(node.terminal)1 else 0)+node.children.values.sumOf{checkNotNull(totals[it])};check(total==node.words);check(node===root||total>0);totals[node]=total}
        }
        return seen.size
    }
}

/** Fixed 26-way representation. Whole-input validation precedes mutation. */
class AsciiTrie{
    private class Node{val children=arrayOfNulls<Node>(26);var terminal=false}
    private val root=Node()
    private fun checked(text:String){require(text.all{it in 'a'..'z'})}
    private fun find(text:String):Node?{checked(text);var node=root;for(c in text)node=node.children[c-'a']?:return null;return node}
    fun insert(word:String):Boolean{checked(word);var node=root;for(c in word){val i=c-'a';node=node.children[i]?:Node().also{node.children[i]=it}};if(node.terminal)return false;node.terminal=true;return true}
    fun contains(word:String):Boolean=find(word)?.terminal==true
    fun hasPrefix(prefix:String):Boolean=find(prefix)!=null
}

/** Immutable weighted prefix+suffix dictionary; maximum original index, not frequency. */
class PrefixSuffixFilter(words:List<String>){
    private class Node{val children=HashMap<Int,Node>();var best= -1}
    private val root=Node()
    init{
        val checked=words.map{scalarUnits(it)}
        for((weight,word)in checked.withIndex())for(start in 0..word.size){
            var node=root;node.best=weight
            for(i in start until word.size){node=node.children.getOrPut(word[i]){Node()};node.best=weight}
            node=node.children.getOrPut(-1){Node()};node.best=weight
            for(key in word){node=node.children.getOrPut(key){Node()};node.best=weight}
        }
    }
    fun query(prefix:String,suffix:String):Int{
        val p=scalarUnits(prefix);val s=scalarUnits(suffix);var node=root
        for(key in s)node=node.children[key]?:return -1
        node=node.children[-1]?:return -1
        for(key in p)node=node.children[key]?:return -1
        return node.best
    }
}
