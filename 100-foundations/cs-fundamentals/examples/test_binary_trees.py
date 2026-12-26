import unittest,itertools
from binary_trees import *

def tree(values):
    root=None
    for value in values:root=insert(root,value)
    return root

class TreeContracts(unittest.TestCase):
    def test_empty(self):
        self.assertEqual((height(None),inorder(None),levels(None),min_depth_nodes(None)),(-1,[],[],0))
    def test_leaf_height_depth(self):
        self.assertEqual((height(Node(7)),min_depth_nodes(Node(7))),(0,1))
    def test_three_traversals(self):
        r=Node(4,Node(2,Node(1),Node(3)),Node(6))
        self.assertEqual(dfs(r,'pre'),[4,2,1,3,6]);self.assertEqual(dfs(r,'in'),[1,2,3,4,6]);self.assertEqual(dfs(r,'post'),[1,3,2,6,4])
    def test_invalid_order(self):
        with self.assertRaises(ValueError):dfs(None,'sideways')
    def test_levels_snapshot(self):
        self.assertEqual(levels(tree([4,2,6,1,3,5,7])),[[4],[2,6],[1,3,5,7]])
    def test_minimum_depth_missing_child_not_leaf(self):
        self.assertEqual(min_depth_nodes(Node(1,Node(2,Node(3)))),3)
    def test_sorted_inserts_degenerate(self):
        self.assertEqual(height(tree(range(40))),39)
    def test_iterative_deep_traversal(self):
        r=tree(range(1500));self.assertEqual(inorder(r),list(range(1500)));self.assertIsNone(search(r,1501))
    def test_structural_shared_child_rejected(self):
        child=Node(1)
        with self.assertRaises(ValueError):require_tree(Node(2,child,child))
    def test_structural_cycle_rejected(self):
        r=Node(1);r.left=r
        with self.assertRaises(ValueError):require_tree(r)
    def test_structural_equal_values_not_same_node(self):
        self.assertEqual(require_tree(Node(1,Node(1),Node(1))),3)
    def test_payload_validation(self):
        with self.assertRaises(ValueError):require_tree(Node(True))
    def test_global_bound_counterexample(self):
        self.assertFalse(valid_bst(Node(10,Node(5),Node(15,Node(3)))))
    def test_duplicate_rejected_by_strict_validator(self):
        self.assertFalse(valid_bst(Node(2,Node(2))))
    def test_integer_extremes(self):
        self.assertTrue(valid_bst(tree([-(2**63),2**63-1,0])))
    def test_insert_duplicate_idempotent(self):
        r=tree([2,1,3]);before=serialize(r);self.assertIs(insert(r,2),r);self.assertEqual(serialize(r),before)
    def test_delete_leaf(self):
        self.assertEqual(inorder(delete(tree([2,1,3]),1)),[2,3])
    def test_delete_one_child_root(self):
        r=Node(2,None,Node(3));child=r.right;self.assertIs(delete(r,2),child)
    def test_delete_two_child_root(self):
        r=tree([5,2,8,6,7,9]);old=r;r=delete(r,5);self.assertIs(r,old);self.assertEqual(r.value,6);self.assertEqual(inorder(r),[2,6,7,8,9]);self.assertTrue(valid_bst(r))
    def test_delete_missing_unchanged(self):
        r=tree([2,1,3]);before=serialize(r);self.assertEqual(serialize(delete(r,9)),before)
    def test_bounded_operation_oracle(self):
        for code0 in range(6**5):
            r=None;expected=set();code=code0
            for _ in range(5):
                op=code%6;value=op%3-1;code//=6
                if op<3:r=insert(r,value);expected.add(value)
                else:r=delete(r,value);expected.discard(value)
                self.assertEqual(inorder(r),sorted(expected));self.assertTrue(valid_bst(r))
    def test_balanced_checks_entire_subtree(self):
        self.assertTrue(balanced(tree([4,2,6,1,3,5,7])));self.assertFalse(balanced(tree(range(8))))
    def test_inverse_twice(self):
        r=tree([4,2,6,1]);before=serialize(r);invert(r);self.assertFalse(valid_bst(r));invert(r);self.assertEqual(serialize(r),before)
    def test_kth_boundaries(self):
        r=tree([4,2,6,1,3]);self.assertEqual([kth(r,i)for i in range(1,6)],sorted([4,2,6,1,3]))
        for k in [0,6,True]:
            with self.assertRaises(ValueError):kth(r,k)
    def test_lca_identity_with_duplicate_values(self):
        a=Node(2);b=Node(2);r=Node(1,a,b);self.assertIs(lca(r,a,b),r);self.assertIs(lca(r,a,a),a)
    def test_lca_missing(self):
        r=Node(1);self.assertIsNone(lca(r,r,Node(1)))
    def test_serialization_records_null_sides(self):
        a=Node(1,Node(2));b=Node(1,None,Node(2));self.assertNotEqual(serialize(a),serialize(b));self.assertEqual(dfs(a),dfs(b))
    def test_serialization_null_and_signed(self):
        self.assertEqual(serialize(None),'#');r=Node(0,Node(-2),Node(3));self.assertTrue(same_tree(r,deserialize(serialize(r))))
    def test_serialization_rejects_malformed(self):
        for text in ['', '1,#', '#,#','01,#,#','+1,#,#','1,,#','#,garbage']:
            with self.subTest(text=text),self.assertRaises(ValueError):deserialize(text)
    def test_serialization_budgets(self):
        for args in [('1,#,#',0,10),('1,2,#,#,#',10,0),('9'*100,10,10),('#',-1,2)]:
            with self.assertRaises(ValueError):deserialize(args[0],args[1],args[2])
    def test_reconstruction_matching_traversals(self):
        for values in itertools.permutations(range(5)):
            r=tree(values);a=reconstruct(dfs(r),inorder(r));self.assertTrue(same_tree(r,a))
    def test_reconstruction_distinct_labels_required(self):
        for pre,ino in [([1,1],[1,1]),([1],[2]),([1,2],[1]),([1,2,3],[3,1,2])]:
            with self.assertRaises(ValueError):reconstruct(pre,ino)
    def test_duplicate_traversal_ambiguity(self):
        a=Node(1,Node(1));b=Node(1,None,Node(1));self.assertEqual(dfs(a),dfs(b));self.assertEqual(inorder(a),inorder(b));self.assertFalse(same_tree(a,b))
    def test_not_binary_search_without_order(self):
        r=Node(5,Node(7),Node(3));self.assertIn(7,inorder(r));self.assertIsNone(search(r,7))
    def test_drop_one_reference_does_not_destroy_alias(self):
        r=Node(1,Node(2));alias=r;r=None;self.assertEqual(alias.left.value,2)

if __name__=='__main__':unittest.main()
