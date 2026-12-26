"""Small immutable shape/proof models; no measured runtime or production layout."""
from functools import lru_cache
from itertools import product
# Shape: None or (left, right), with payload order supplied independently.
@lru_cache(None)
def shapes(size):
    if type(size)is not int or size<0:raise ValueError('nonnegative exact size')
    if size==0:return (None,)
    return tuple((a,b)for left in range(size)for a in shapes(left)for b in shapes(size-1-left))
def height(t):return -1 if t is None else 1+max(height(t[0]),height(t[1]))
def avl(t):return t is None or abs(height(t[0])-height(t[1]))<=1 and avl(t[0])and avl(t[1])
def minimum_avl_nodes(h):
    if type(h)is not int or h< -1:raise ValueError('edge height at least -1')
    a,b=0,1
    if h== -1:return a
    for _ in range(h):a,b=b,1+a+b
    return b
def fibonacci(n):
    if type(n)is not int or n<0:raise ValueError('nonnegative index')
    a,b=0,1
    for _ in range(n):a,b=b,a+b
    return a
# Colored node: (is_red, left, right). Null contributes zero internal blacks.
def rb_black_height(t):
    if t is None:return 0
    red,left,right=t
    a,b=rb_black_height(left),rb_black_height(right)
    if a is None or b is None or a!=b:return None
    if red and ((left is not None and left[0])or(right is not None and right[0])):return None
    return a+(not red)
def colorings(shape):
    if shape is None:return (None,)
    return tuple((red,a,b)for red in (False,True)for a in colorings(shape[0])for b in colorings(shape[1]))
def colored_shape(t):return None if t is None else (colored_shape(t[1]),colored_shape(t[2]))
def colored_size(t):return 0 if t is None else 1+colored_size(t[1])+colored_size(t[2])
def inorder(t):return []if t is None else inorder(t[1])+[t[0]]+inorder(t[2])
def rotate_right(t):
    if t is None or t[1]is None:raise ValueError('left child required')
    y,x=t,t[1]
    return x[0],x[1],(y[0],x[2],y[2])

if __name__=='__main__':
    assert [minimum_avl_nodes(h)for h in range(-1,5)]==[0,1,2,4,7,12]
    assert all(minimum_avl_nodes(h)==fibonacci(h+3)-1 for h in range(-1,20))
    before=(5,(2,(1,None,None),(4,None,None)),(8,None,None))
    assert inorder(rotate_right(before))==inorder(before)
    print('Three balanced-tree model assertions passed.')
