"""Case-sensitive scalar-value tries; no implicit normalization or locale collation."""
from dataclasses import dataclass,field

def units(text):
    if not isinstance(text,str)or any(0xD800<=ord(c)<=0xDFFF for c in text):
        raise ValueError('well-formed Unicode scalar string required')
    return text

@dataclass(eq=False)
class Node:
    children:dict=field(default_factory=dict)
    terminal:bool=False
    words:int=0

class Trie:
    def __init__(self):self.root=Node()
    def _find(self,text):
        units(text);node=self.root
        for char in text:
            node=node.children.get(char)
            if node is None:return None
        return node
    def insert(self,word):
        units(word);node=self.root;path=[node]
        for char in word:
            child=node.children.get(char)
            if child is None:child=Node();node.children[char]=child
            node=child;path.append(node)
        if node.terminal:return False
        node.terminal=True
        for item in path:item.words+=1
        return True
    def contains(self,word):
        node=self._find(word);return node is not None and node.terminal
    def has_prefix(self,prefix):return self._find(prefix)is not None
    def count_prefix(self,prefix):
        node=self._find(prefix);return 0 if node is None else node.words
    def delete(self,word):
        units(word);node=self.root;nodes=[node];path=[]
        for char in word:
            child=node.children.get(char)
            if child is None:return False
            path.append((node,char));node=child;nodes.append(node)
        if not node.terminal:return False
        node.terminal=False
        for item in nodes:item.words-=1
        for parent,char in reversed(path):
            if parent.children[char].words:break
            del parent.children[char]
        return True
    def completions(self,prefix,limit=None):
        if limit is not None and (type(limit)is not int or limit<0):raise ValueError('nonnegative result limit')
        start=self._find(prefix)
        if start is None or limit==0:return []
        output=[];path=list(prefix)
        # Entry events emit once; iterators retain pending children without path copies.
        stack=[(start,iter(sorted(start.children)),False)]
        while stack:
            node,children,entered=stack[-1]
            if not entered:
                stack[-1]=(node,children,True)
                if node.terminal:
                    output.append(''.join(path))
                    if limit is not None and len(output)>=limit:break
            try:char=next(children)
            except StopIteration:
                stack.pop()
                if stack:path.pop()
                continue
            child=node.children[char];path.append(char)
            stack.append((child,iter(sorted(child.children)),False))
        return output
    def matches(self,pattern):
        units(pattern);stack=[(self.root,0)]
        while stack:
            node,index=stack.pop()
            if index==len(pattern):
                if node.terminal:return True
                continue
            char=pattern[index]
            if char=='.':stack.extend((child,index+1)for child in node.children.values())
            elif char in node.children:stack.append((node.children[char],index+1))
        return False
    def validate(self):
        seen=set();totals={};stack=[(self.root,False)]
        while stack:
            node,done=stack.pop()
            if not done:
                assert id(node)not in seen;seen.add(id(node));stack.append((node,True))
                for char,child in node.children.items():
                    assert len(char)==1;units(char);stack.append((child,False))
            else:
                total=int(node.terminal)+sum(totals[id(child)]for child in node.children.values())
                assert total==node.words
                assert node is self.root or total>0
                totals[id(node)]=total
        return len(seen)

class PrefixSuffixFilter:
    """Immutable dictionary, largest original index; -1 is outside Unicode scalars."""
    def __init__(self,words):
        self.root={};self.best={id(self.root):-1}
        for weight,word in enumerate(words):
            cp=tuple(map(ord,units(word)))
            for start in range(len(cp)+1):
                node=self.root;self.best[id(node)]=weight
                for unit in cp[start:]+(-1,)+cp:
                    node=node.setdefault(unit,{});self.best[id(node)]=weight
    def query(self,prefix,suffix):
        key=tuple(map(ord,units(suffix)))+(-1,)+tuple(map(ord,units(prefix)))
        node=self.root
        for unit in key:
            if unit not in node:return -1
            node=node[unit]
        return self.best[id(node)]

def find_board_words(board,words):
    """Four-neighbor paths, one scalar per cell, no reused cell, sources unchanged.
    Recursive backtracking for bounded boards; depth <= min(cells,max word length).
    Empty dictionary entries are ignored because answers require a positive path.
    """
    rows=len(board);cols=len(board[0])if rows else 0
    if any(len(row)!=cols for row in board):raise ValueError('rectangular board required')
    for row in board:
        for char in row:
            if len(units(char))!=1:raise ValueError('one scalar per board cell')
    trie=Trie()
    for word in words:
        units(word)
        if word:trie.insert(word)
    found=set();visited=set();path=[]
    def visit(r,c,node):
        if not(0<=r<rows and 0<=c<cols)or(r,c)in visited:return
        char=board[r][c];child=node.children.get(char)
        if child is None:return
        visited.add((r,c));path.append(char)
        try:
            if child.terminal:found.add(''.join(path))
            for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:visit(r+dr,c+dc,child)
        finally:path.pop();visited.remove((r,c))
    for r in range(rows):
        for c in range(cols):visit(r,c,trie.root)
    return sorted(found)

if __name__=='__main__':
    trie=Trie()
    for word in ['car','card','cat','']:trie.insert(word)
    assert trie.contains('car')and not trie.contains('ca')
    assert trie.delete('car')and trie.contains('card')
    assert trie.completions('ca')==['card','cat']
    assert trie.count_prefix('')==3
    assert trie.matches('c..')
    assert PrefixSuffixFilter(['apple','ample']).query('a','le')==1
    print('Six trie-model main assertions passed.')
