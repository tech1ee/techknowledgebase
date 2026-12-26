import itertools
import unittest
from linked_lists import Node, LinkedChain, reverse, cycle_entry


class ContainerContracts(unittest.TestCase):
    def test_empty_state(self):
        a=LinkedChain(); a.validate(); self.assertEqual((len(a),a.snapshot()),(0,[]))
    def test_head_order(self):
        a=LinkedChain(); a.add_first(1); a.add_first(2); a.validate(); self.assertEqual(a.snapshot(),[2,1])
    def test_tail_order(self):
        a=LinkedChain(); a.add_last(1); a.add_last(2); a.validate(); self.assertEqual(a.snapshot(),[1,2])
    def test_nullable_payload_decrements_size(self):
        a=LinkedChain(); a.add_last(None); self.assertIsNone(a.remove_first()); a.validate(); self.assertEqual(len(a),0)
    def test_empty_removal_refused(self):
        with self.assertRaises(IndexError): LinkedChain().remove_first()
    def test_last_removal_then_refill(self):
        a=LinkedChain(); a.add_last(1); a.remove_first(); a.add_last(2); a.validate(); self.assertEqual(a.snapshot(),[2])
    def test_valid_index_can_return_none(self):
        a=LinkedChain(); a.add_last(None); self.assertIsNone(a[0])
    def test_invalid_indices_separate_from_data(self):
        a=LinkedChain(); a.add_last(None)
        for index in [-1,1,True,1.5]:
            with self.assertRaises(IndexError): _=a[index]
    def test_reverse_updates_tail(self):
        a=LinkedChain(); a.add_last(1); a.add_last(2); a.reverse(); a.add_last(0); a.validate(); self.assertEqual(a.snapshot(),[2,1,0])
    def test_empty_reverse(self):
        a=LinkedChain(); a.reverse(); a.validate()
    def test_clear_then_refill(self):
        a=LinkedChain(); a.add_first(1); a.clear(); a.validate(); a.add_last(2); a.validate()
    def test_snapshot_storage_is_separate(self):
        a=LinkedChain(); a.add_first(1); saved=a.snapshot(); saved.append(9); self.assertEqual(a.snapshot(),[1])
    def test_snapshot_payload_is_shared(self):
        payload=[]; a=LinkedChain(); a.add_first(payload); saved=a.snapshot(); payload.append(9); self.assertEqual(saved,[[9]])
    def test_bounded_operation_sequence_oracle(self):
        for trace in itertools.product(range(5),repeat=5):
            a=LinkedChain(); expected=[]
            for step,operation in enumerate(trace):
                if operation==0:a.add_first(None); expected.insert(0,None)
                elif operation==1:a.add_last(step); expected.append(step)
                elif operation==2:
                    if expected:self.assertEqual(a.remove_first(),expected.pop(0))
                    else:
                        with self.assertRaises(IndexError):a.remove_first()
                elif operation==3:a.reverse(); expected.reverse()
                else:a.clear(); expected.clear()
                a.validate(); self.assertEqual(a.snapshot(),expected); self.assertEqual(len(a),len(expected))


class NodeContracts(unittest.TestCase):
    def test_identity_not_payload_equality(self):
        a,b=Node(1),Node(1); self.assertIsNot(a,b); self.assertNotEqual(a,b)
    def test_empty_cycle_and_reverse(self):
        self.assertIsNone(cycle_entry(None)); self.assertIsNone(reverse(None))
    def test_raw_reverse_exact_identities(self):
        third=Node(3); second=Node(2,third); first=Node(1,second)
        result=reverse(first); self.assertIs(result,third); self.assertIs(third.next,second); self.assertIs(second.next,first); self.assertIsNone(first.next)
    def test_reverse_twice(self):
        second=Node(2); first=Node(1,second); self.assertIs(reverse(reverse(first)),first); self.assertIs(first.next,second)
    def test_self_cycle(self):
        a=Node(1); a.next=a; self.assertIs(cycle_entry(a),a)
    def test_equal_values_do_not_create_cycle(self):
        self.assertIsNone(cycle_entry(Node(1,Node(1,Node(1)))))
    def test_bounded_cycle_entry_identity_oracle(self):
        for mu in range(9):
            for length in range(1,9):
                a=[Node(1)for _ in range(mu+length)]
                for first,second in zip(a,a[1:]):first.next=second
                a[-1].next=a[mu]
                seen=set(); current=a[0]
                while current not in seen:seen.add(current); current=current.next
                self.assertIs(cycle_entry(a[0]),current)
    def test_reverse_cycle_refuses_before_write(self):
        a=Node(1); a.next=a
        with self.assertRaises(ValueError):reverse(a)
        self.assertIs(a.next,a)
    def test_shared_tail_alias_sees_mutation(self):
        shared=Node(2,Node(3)); a=Node(1,shared); other=Node(9,shared)
        reverse(a); self.assertIs(other.next.next,a)


if __name__=='__main__':unittest.main()
