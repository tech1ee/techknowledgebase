import unittest,itertools,dataclasses
from persistent_models import PersistentTree,UndoArray,KthSmallest,Persistent2DSum
class Checks(unittest.TestCase):
    def tree(self,a):return PersistentTree(a,0,lambda a,b:a+b)
    def test_old_branch_versions_and_all_ranges(self):
        for trace in itertools.product(range(6),repeat=3):
            t=self.tree([1,2,3]);copies=[[1,2,3]]
            for step,action in enumerate(trace):
                base=action%len(copies);index=(action//2)%3;value=step*5-action
                v=t.set(base,index,value);a=copies[base].copy();a[index]=value;copies.append(a);self.assertEqual(v,len(copies)-1)
                for version,array in enumerate(copies):
                    self.assertEqual(t.to_list(version),array)
                    for l in range(4):
                        for r in range(l,4):self.assertEqual(t.fold(version,l,r),sum(array[l:r]))
    def test_identity_sharing_and_new_nodes(self):
        t=self.tree(range(8));before=t.root(0);v=t.set(0,2,99);after=t.root(v)
        self.assertIs(before.right,after.right);self.assertIs(before.left.left,after.left.left);self.assertIs(before.left.right.right,after.left.right.right)
        self.assertIsNot(before.left.right.left,after.left.right.left)
        def nodes(n):return set()if n is None else {id(n)}|nodes(n.left)|nodes(n.right)
        self.assertEqual(len(nodes(after)-nodes(before)),4);self.assertEqual(len(nodes(before)&nodes(after)),11)
    def test_immutable_node_refuses_assignment(self):
        t=self.tree([1])
        with self.assertRaises(dataclasses.FrozenInstanceError):t.root(0).aggregate=9
    def test_empty_ranges_structure_and_bounds(self):
        t=self.tree([]);self.assertEqual(t.fold(0,0,0),0);self.assertEqual(t.to_list(0),[])
        with self.assertRaises(ValueError):t.set(0,0,1)
        for l,r in ((-1,0),(0,1),(1,0)):
            with self.assertRaises(ValueError):t.fold(0,l,r)
    def test_invalid_versions_points_and_atomicity(self):
        t=self.tree([1,2])
        for v in (-1,1,True):
            with self.assertRaises(ValueError):t.fold(v,0,1)
        for i in (-1,2,True):
            with self.assertRaises(ValueError):t.set(0,i,3)
        self.assertEqual(len(t._roots),1)
    def test_release_root_preserves_shared_live_branch(self):
        t=self.tree([1,2,3,4]);v=t.set(0,0,9);t.release(0);self.assertEqual(t.to_list(v),[9,2,3,4])
        with self.assertRaises(ValueError):t.fold(0,0,4)
        with self.assertRaises(ValueError):t.release(0)
    def test_release_empty_differs_from_live_empty(self):
        t=self.tree([]);self.assertEqual(t.to_list(0),[]);t.release(0)
        with self.assertRaises(ValueError):t.to_list(0)
    def test_source_copy(self):
        a=[1,2,3];t=self.tree(a);a[0]=9;self.assertEqual(t.get(0,0),1)
    def test_generic_nullable_payload(self):
        t=PersistentTree([None,'x'],None,lambda a,b:a if a is not None else b);v=t.set(0,1,None);self.assertIsNone(t.get(0,0));self.assertEqual(t.to_list(v),[None,None])
    def test_ordered_noncommutative_fold(self):
        t=PersistentTree(list('abcdef'),'',lambda a,b:a+b);v=t.set(0,2,'X');self.assertEqual(t.fold(0,1,5),'bcde');self.assertEqual(t.fold(v,1,5),'bXde')
    def test_exact_large_sums(self):
        t=self.tree([10**100]*3);v=t.set(0,1,-10**101);self.assertEqual(t.fold(v,0,3),-8*10**100)
    def test_noop_still_creates_version(self):
        t=self.tree([1]);v=t.set(0,0,1);self.assertEqual(v,1);self.assertIsNot(t.root(0),t.root(v))
    def test_undo_redo_and_branch_cursor(self):
        u=UndoArray([0,0]);u.set(0,1);u.set(1,2);self.assertTrue(u.undo());u.set(1,9);self.assertEqual(u.values(),[1,9]);self.assertFalse(u.redo());self.assertTrue(u.undo());self.assertEqual(u.values(),[1,0]);self.assertTrue(u.undo());self.assertEqual(u.values(),[0,0]);self.assertTrue(u.redo());self.assertEqual(u.values(),[1,0])
    def test_undo_history_exhaustive_reference(self):
        for actions in itertools.product('sur',repeat=5):
            u=UndoArray([0]);history=[[0]];cursor=0
            for step,action in enumerate(actions):
                if action=='s':u.set(0,step+1);history=history[:cursor+1]+[[step+1]];cursor+=1
                elif action=='u':self.assertEqual(u.undo(),cursor>0);cursor=max(0,cursor-1)
                else:self.assertEqual(u.redo(),cursor+1<len(history));cursor=min(cursor+1,len(history)-1)
                self.assertEqual(u.values(),history[cursor])
    def test_invalid_edit_keeps_redo(self):
        u=UndoArray([0]);u.set(0,1);u.undo()
        with self.assertRaises(ValueError):u.set(1,2)
        self.assertTrue(u.redo());self.assertEqual(u.values(),[1])
    def test_kth_all_ternary_arrays(self):
        for a in itertools.product((-1,0,2),repeat=5):
            t=KthSmallest(a)
            for l in range(5):
                for r in range(l+1,6):
                    ordered=sorted(a[l:r])
                    for k,v in enumerate(ordered,1):self.assertEqual(t.query(l,r,k),v)
    def test_kth_extremes_duplicates_and_rank_refusal(self):
        t=KthSmallest([-(1<<31),(1<<31)-1,-(1<<31)]);self.assertEqual(t.query(0,3,2),-(1<<31))
        for l,r,k in ((0,3,0),(0,3,4),(0,0,1),(-1,1,1),(0,4,1)):
            with self.assertRaises(ValueError):t.query(l,r,k)
        with self.assertRaises(ValueError):KthSmallest([]).query(0,0,1)
    def test_2d_every_rectangle_and_empty(self):
        a=[[1,2,3],[4,5,6],[7,8,9]];t=Persistent2DSum(a)
        for top in range(4):
            for bottom in range(top,4):
                for left in range(4):
                    for right in range(left,4):self.assertEqual(t.query(top,left,bottom,right),sum(a[i][j]for i in range(top,bottom)for j in range(left,right)))
    def test_2d_exact_overflow_and_input_snapshot(self):
        a=[[10**100]*2,[-10**100,1]];t=Persistent2DSum(a);a[0][0]=0;self.assertEqual(t.query(0,0,2,2),10**100+1)
    def test_2d_invalid_shapes_and_empty_dimensions(self):
        for a in ([],[[]]):self.assertEqual(Persistent2DSum(a).query(0,0,len(a),0),0)
        with self.assertRaises(ValueError):Persistent2DSum([[1],[]])
        with self.assertRaises(ValueError):Persistent2DSum([[1]]).query(0,0,2,1)
    def test_shallow_payload_counterexample(self):
        item=[];t=PersistentTree([item],None,lambda a,b:a);item.append(7);self.assertEqual(t.get(0,0),[7])
    def test_fat_history_timestamp_branch_counterexample(self):
        parents={0:None,1:0,2:0};changes={0:'base',1:'left'};ancestor=2
        while ancestor not in changes:ancestor=parents[ancestor]
        self.assertEqual(changes[ancestor],'base')
        self.assertEqual([v for ts,v in sorted(changes.items())if ts<=2][-1],'left')
if __name__=='__main__':unittest.main()
