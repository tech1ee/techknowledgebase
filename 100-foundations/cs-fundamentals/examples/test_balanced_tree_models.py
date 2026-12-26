import unittest
from balanced_tree_models import *
class BalanceModels(unittest.TestCase):
 def test_height_empty_leaf(self):self.assertEqual((height(None),height((None,None))),(-1,0))
 def test_minimum_bases(self):self.assertEqual([minimum_avl_nodes(h)for h in range(-1,5)],[0,1,2,4,7,12])
 def test_fibonacci_index(self):
  for h in range(-1,40):self.assertEqual(minimum_avl_nodes(h),fibonacci(h+3)-1)
 def test_wrong_shift_counterexample(self):self.assertNotEqual(minimum_avl_nodes(0),fibonacci(2)-1)
 def test_recurrence(self):
  for h in range(1,30):self.assertEqual(minimum_avl_nodes(h),1+minimum_avl_nodes(h-1)+minimum_avl_nodes(h-2))
 def test_invalid_height(self):
  for h in [-2,1.5,True]:
   with self.assertRaises(ValueError):minimum_avl_nodes(h)
 def test_catalan_shape_counts(self):self.assertEqual([len(shapes(n))for n in range(6)],[1,1,2,5,14,42])
 def test_exhaustive_small_avl_minimum(self):
  observed={}
  for n in range(10):
   for t in shapes(n):
    if avl(t):observed[height(t)]=min(n,observed.get(height(t),n))
  for h,n in observed.items():self.assertEqual(n,minimum_avl_nodes(h))
 def test_balance_checks_descendants(self):
  bad=(((None,None),None),None);self.assertFalse(avl(bad))
 def test_rotation_preserves_order_and_middle(self):
  t=(5,(2,(1,None,None),(4,None,None)),(8,None,None));r=rotate_right(t)
  self.assertEqual(inorder(r),[1,2,4,5,8]);self.assertEqual(r[2][1],(4,None,None))
 def test_rotation_requires_child(self):
  for t in [None,(1,None,None)]:
   with self.assertRaises(ValueError):rotate_right(t)
 def test_rb_null_black_height(self):self.assertEqual(rb_black_height(None),0)
 def test_rb_equal_black_paths(self):self.assertEqual(rb_black_height((False,(True,None,None),(True,None,None))),1)
 def test_rb_red_pair_rejected(self):self.assertIsNone(rb_black_height((False,(True,(True,None,None),None),None)))
 def test_rb_black_mismatch_rejected(self):self.assertIsNone(rb_black_height((False,(False,None,None),None)))
 def test_rb_black_height_not_avl_height(self):
  t=(False,(True,(False,(True,None,None),(True,None,None)),(False,None,None)),(False,None,None))
  self.assertIsNotNone(rb_black_height(t));self.assertFalse(avl(colored_shape(t)))
 def test_exhaustive_small_rb_height_bound(self):
  checked=0
  for n in range(1,7):
   for t in shapes(n):
    for c in colorings(t):
     bh=rb_black_height(c)
     if not c[0]and bh is not None:
      checked+=1;self.assertGreaterEqual(n,2**bh-1);self.assertLessEqual(height(t)+1,2*bh)
  self.assertGreater(checked,20)
 def test_root_normalization_adds_uniform_black(self):
  red=(True,(False,None,None),(False,None,None));black=(False,red[1],red[2]);self.assertEqual(rb_black_height(black),rb_black_height(red)+1)

if __name__=='__main__':unittest.main()
