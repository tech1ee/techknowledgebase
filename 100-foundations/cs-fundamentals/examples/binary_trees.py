"""Finite proper binary trees; algorithms assume no cycles or shared child nodes."""
from dataclasses import dataclass
from collections import deque

@dataclass(eq=False)
class Node:
    value: int
    left: 'Node | None' = None
    right: 'Node | None' = None


def require_tree(root):
    """Optional identity-based boundary validation; O(n) retained identities."""
    seen=set();stack=[root] if root is not None else []
    while stack:
        node=stack.pop()
        if id(node) in seen:raise ValueError('cycle or shared child: not a proper tree')
        if type(node.value) is not int:raise ValueError('exact integer payload required')
        seen.add(id(node))
        if node.right is not None:stack.append(node.right)
        if node.left is not None:stack.append(node.left)
    return len(seen)


def inorder(root):
    result=[];stack=[];current=root
    while current is not None or stack:
        while current is not None:stack.append(current);current=current.left
        current=stack.pop();result.append(current.value);current=current.right
    return result


def dfs(root, order='pre'):
    if order not in ('pre','in','post'):raise ValueError('unknown order')
    result=[]
    def visit(node):
        if node is None:return
        if order=='pre':result.append(node.value)
        visit(node.left)
        if order=='in':result.append(node.value)
        visit(node.right)
        if order=='post':result.append(node.value)
    visit(root);return result


def levels(root):
    if root is None:return []
    queue=deque([root]);result=[]
    while queue:
        level=[]
        for _ in range(len(queue)):
            node=queue.popleft();level.append(node.value)
            if node.left is not None:queue.append(node.left)
            if node.right is not None:queue.append(node.right)
        result.append(level)
    return result


def height(root):
    if root is None:return -1
    return 1+max(height(root.left),height(root.right))


def min_depth_nodes(root):
    if root is None:return 0
    queue=deque([(root,1)])
    while queue:
        node,depth=queue.popleft()
        if node.left is None and node.right is None:return depth
        if node.left is not None:queue.append((node.left,depth+1))
        if node.right is not None:queue.append((node.right,depth+1))
    raise AssertionError('unreachable for a proper finite tree')


def valid_bst(root):
    stack=[(root,None,None)]
    while stack:
        node,lower,upper=stack.pop()
        if node is None:continue
        if lower is not None and node.value<=lower:return False
        if upper is not None and node.value>=upper:return False
        stack.append((node.left,lower,node.value));stack.append((node.right,node.value,upper))
    return True


def search(root,value):
    while root is not None:
        if value==root.value:return root
        root=root.left if value<root.value else root.right
    return None


def insert(root,value):
    if root is None:return Node(value)
    current=root
    while True:
        if value==current.value:return root
        side='left' if value<current.value else 'right'
        child=getattr(current,side)
        if child is None:setattr(current,side,Node(value));return root
        current=child


def delete(root,value):
    if root is None:return None
    if value<root.value:root.left=delete(root.left,value)
    elif value>root.value:root.right=delete(root.right,value)
    else:
        if root.left is None:return root.right
        if root.right is None:return root.left
        successor=root.right
        while successor.left is not None:successor=successor.left
        root.value=successor.value
        root.right=delete(root.right,successor.value)
    return root


def balanced(root):
    def visit(node):
        if node is None:return 0
        left=visit(node.left)
        if left<0:return -1
        right=visit(node.right)
        if right<0 or abs(left-right)>1:return -1
        return 1+max(left,right)
    return visit(root)>=0


def same_tree(a,b):
    if a is None or b is None:return a is b
    return a.value==b.value and same_tree(a.left,b.left) and same_tree(a.right,b.right)


def invert(root):
    if root is not None:root.left,root.right=invert(root.right),invert(root.left)
    return root


def kth(root,k):
    if type(k)is not int or k<1:raise ValueError('rank starts at one')
    stack=[];current=root
    while current is not None or stack:
        while current is not None:stack.append(current);current=current.left
        current=stack.pop();k-=1
        if k==0:return current.value
        current=current.right
    raise ValueError('rank exceeds size')


def lca(root,first,second):
    """General tree, node identities; return None unless both are present."""
    if root is None or first is None or second is None:return None
    parent={root:None};stack=[root]
    while stack and (first not in parent or second not in parent):
        node=stack.pop()
        for child in (node.left,node.right):
            if child is not None:parent[child]=node;stack.append(child)
    if first not in parent or second not in parent:return None
    ancestors=set();current=first
    while current is not None:ancestors.add(current);current=parent[current]
    current=second
    while current not in ancestors:current=parent[current]
    return current


def serialize(root):
    tokens=[];stack=[root]
    while stack:
        node=stack.pop()
        if node is None:tokens.append('#')
        else:tokens.append(str(node.value));stack.extend([node.right,node.left])
    return ','.join(tokens)


def deserialize(text,max_nodes=10000,max_depth=200):
    """Strict bounded grammar. Recursive parser budget checked before descent."""
    if type(max_nodes)is not int or max_nodes<0 or type(max_depth)is not int or max_depth<0:raise ValueError('invalid budgets')
    if not isinstance(text,str)or len(text)>max(1,max_nodes*32+1):raise ValueError('input byte/character budget')
    tokens=iter(text.split(','));count=0
    def parse(depth):
        nonlocal count
        try:token=next(tokens)
        except StopIteration:raise ValueError('truncated tree')from None
        if token=='#':return None
        if depth>max_depth or count>=max_nodes:raise ValueError('node/depth budget')
        import re
        if re.fullmatch(r'0|-?[1-9][0-9]{0,18}',token)is None:raise ValueError('canonical integer token required')
        count+=1;node=Node(int(token));node.left=parse(depth+1);node.right=parse(depth+1);return node
    root=parse(0)
    try:next(tokens)
    except StopIteration:return root
    raise ValueError('trailing tokens')


def reconstruct(preorder,inorder_values):
    """Distinct integer labels, consistent traversal pair, bounded caller depth."""
    if len(preorder)!=len(inorder_values)or len(set(inorder_values))!=len(inorder_values)or set(preorder)!=set(inorder_values):raise ValueError('distinct matching labels required')
    positions={value:i for i,value in enumerate(inorder_values)};cursor=0
    def build(start,end):
        nonlocal cursor
        if start==end:return None
        if cursor>=len(preorder):raise ValueError('truncated preorder')
        value=preorder[cursor];cursor+=1;pivot=positions[value]
        if not start<=pivot<end:raise ValueError('inconsistent traversals')
        node=Node(value);node.left=build(start,pivot);node.right=build(pivot+1,end);return node
    root=build(0,len(inorder_values))
    if cursor!=len(preorder):raise ValueError('unused traversal labels')
    return root

if __name__=='__main__':
    root=None
    for value in [8,3,10,1,6,14,4,7,13]:root=insert(root,value)
    assert inorder(root)==[1,3,4,6,7,8,10,13,14]
    assert height(root)==3
    assert valid_bst(root)
    assert same_tree(root,deserialize(serialize(root)))
    assert inorder(delete(root,3))==[1,4,6,7,8,10,13,14]
    print('Five binary-tree main assertions passed.')
