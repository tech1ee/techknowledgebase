from collections import Counter, defaultdict
from fractions import Fraction
import itertools
import math
import sys
import unittest
from hash_models import (ChainedTable, LinearProbe, collision_probability,
    affine, seeds, universal_pair_collisions, StaticPerfectMap, PRIME)


class CollisionKey:
    def __init__(self, value): self.value=value
    def __hash__(self): return 0
    def __eq__(self, other): return isinstance(other,CollisionKey) and self.value==other.value


class ChainingAndLibraries(unittest.TestCase):
    def test_stored_none_is_present(self):
        a=ChainedTable();a.put('x',None);self.assertTrue(a.contains('x'));self.assertIsNone(a.get('x'));self.assertFalse(a.contains('y'))
    def test_null_key_and_false_value(self):
        a=ChainedTable();a.put(None,False);self.assertIs(a.get(None),False);self.assertTrue(a.contains(None))
    def test_update_retains_size(self):
        a=ChainedTable();a.put(1,3);self.assertEqual(a.put(1,4),3);self.assertEqual(a.size,1)
    def test_collision_resolution_uses_equality(self):
        a=ChainedTable(1)
        for i in range(20):a.put(CollisionKey(i),i)
        self.assertEqual([a.get(CollisionKey(i))for i in range(20)],list(range(20)))
    def test_load_above_one_can_still_work(self):
        a=ChainedTable(1)
        for i in range(20):a.put(i,i)
        self.assertEqual(a.size/len(a.buckets),20);self.assertEqual(a.get(19),19)
    def test_delete_none_and_absence(self):
        a=ChainedTable();a.put('x',None);self.assertIsNone(a.remove('x'));self.assertFalse(a.contains('x'));self.assertEqual(a.size,0);a.remove('x');self.assertEqual(a.size,0)
    def test_negative_hash_key(self):
        a=ChainedTable();a.put(-123,7);self.assertEqual(a.get(-123),7)
    def test_nonreflexive_key_identity(self):
        a=ChainedTable();key=float('nan');a.put(key,'saved');self.assertEqual(a.get(key),'saved');self.assertFalse(a.contains(float('nan')))
    def test_invalid_capacity(self):
        for capacity in [0,-1,True]:
            with self.assertRaises(ValueError):ChainedTable(capacity)
    def test_chaining_bounded_map_oracle(self):
        for trace in itertools.product(range(9),repeat=4):
            a=ChainedTable(2);expected={}
            for step,operation in enumerate(trace):
                key=operation%3-1
                if operation//3==0:
                    value=None if step%2==0 else step;a.put(key,value);expected[key]=value
                elif operation//3==1:self.assertEqual(a.remove(key),expected.pop(key,None))
                else:self.assertEqual(a.get(key),expected.get(key))
                self.assertEqual(a.size,len(expected))
                for k in range(-1,2):self.assertEqual(a.contains(k),k in expected);self.assertEqual(a.get(k),expected.get(k))
    def test_python_bool_and_one_key_equivalence(self):
        values={True:'a'};values[1]='b';self.assertEqual(len(values),1);self.assertEqual(values[True],'b')
    def test_python_insertion_order_update_and_reinsert(self):
        values={2:'b',1:'a'};values[2]='B';self.assertEqual(list(values),[2,1]);del values[2];values[2]='new';self.assertEqual(list(values),[1,2])
    def test_defaultdict_get_does_not_insert(self):
        values=defaultdict(list);self.assertIsNone(values.get('x'));self.assertNotIn('x',values);self.assertEqual(values['x'],[]);self.assertIn('x',values)
    def test_setdefault_preserves_none(self):
        values={'x':None};self.assertIsNone(values.setdefault('x',7));self.assertIsNone(values['x'])
    def test_counter_absent_zero_is_not_membership(self):
        values=Counter('aab');self.assertEqual(values['missing'],0);self.assertNotIn('missing',values);self.assertEqual(values.most_common(2),[('a',2),('b',1)])
    def test_mutable_hash_contract_violation(self):
        class Key:
            def __init__(self):self.number=0
            def __hash__(self):return self.number
            def __eq__(self,other):return self is other
        key=Key();values={key:'saved'};key.number=1;self.assertNotIn(key,values);self.assertEqual(len(values),1);key.number=0;self.assertEqual(values[key],'saved')
    def test_unhashable_list_and_nested_tuple(self):
        for key in [[],([],)] :
            with self.assertRaises(TypeError):hash(key)
        self.assertIsInstance(hash((1,2)),int)


class ProbeContracts(unittest.TestCase):
    def test_empty_lookup(self):self.assertEqual(LinearProbe(3).lookup(0),(False,None,1))
    def test_collision_wrap_and_negative(self):
        a=LinearProbe(3);a.put(2,'a');a.put(5,'b');a.put(-1,'c');self.assertEqual([a.lookup(k)[1]for k in [2,5,-1]],['a','b','c'])
    def test_deleted_slot_does_not_stop_lookup(self):
        a=LinearProbe(5);a.put(0,'a');a.put(5,'b');a.remove(0);self.assertEqual(a.lookup(5)[:2],(True,'b'))
    def test_tombstone_does_not_duplicate_existing_key(self):
        a=LinearProbe(5);a.put(0,'a');a.put(5,'b');a.remove(0);a.put(5,'new');self.assertEqual(a.size,1);self.assertEqual(a.lookup(5)[:2],(True,'new'))
    def test_all_deleted_table_terminates_and_reuses(self):
        a=LinearProbe(2);a.put(0,0);a.put(1,1);a.remove(0);a.remove(1);self.assertEqual(a.lookup(9),(False,None,2));a.put(3,None);self.assertEqual(a.lookup(3)[:2],(True,None))
    def test_full_absent_lookup_is_bounded(self):
        a=LinearProbe(2);a.put(0,0);a.put(1,1);self.assertEqual(a.lookup(2),(False,None,2))
    def test_full_insert_refused_but_update_allowed(self):
        a=LinearProbe(2);a.put(0,0);a.put(1,1)
        with self.assertRaises(OverflowError):a.put(2,2)
        a.put(1,9);self.assertEqual(a.lookup(1)[:2],(True,9));self.assertEqual(a.size,2)
    def test_probe_bounded_map_oracle(self):
        for capacity in [1,3,5]:
            for trace in itertools.product(range(9),repeat=4):
                a=LinearProbe(capacity);expected={}
                for step,operation in enumerate(trace):
                    key=(operation%3)*5
                    if operation//3==0:
                        value=None if step%2==0 else step
                        if key not in expected and len(expected)==capacity:
                            with self.assertRaises(OverflowError):a.put(key,value)
                        else:a.put(key,value);expected[key]=value
                    elif operation//3==1:
                        present=key in expected;old=expected.pop(key,None);self.assertEqual(a.remove(key)[:2],(present,old))
                    for k in [0,5,10]:
                        found,value,probes=a.lookup(k);self.assertEqual((found,value),(k in expected,expected.get(k)));self.assertTrue(1<=probes<=capacity)
                    self.assertEqual(a.size,len(expected))
    def test_probe_invalid_domain(self):
        with self.assertRaises(ValueError):LinearProbe(0)
        with self.assertRaises(ValueError):LinearProbe().put(True,1)


class ProbabilityAndStaticLayouts(unittest.TestCase):
    def test_birthday_no_pair_and_pigeonhole(self):
        self.assertEqual(collision_probability(5,0),0);self.assertEqual(collision_probability(5,1),0);self.assertEqual(collision_probability(5,6),1)
    def test_birthday_twenty_three(self):self.assertGreater(collision_probability(365,23),Fraction(1,2))
    def test_square_root_threshold_claim_is_false(self):self.assertLess(collision_probability(10000,100),Fraction(1,2))
    def test_birthday_exact_enumeration(self):
        for buckets in range(1,6):
            for keys in range(5):
                assignments=list(itertools.product(range(buckets),repeat=keys))
                collided=sum(len(set(a))<keys for a in assignments)
                self.assertEqual(collision_probability(buckets,keys),Fraction(collided,len(assignments)))
    def test_probability_invalid_inputs(self):
        for buckets,keys in [(0,1),(2,-1),(True,2)]:
            with self.assertRaises(ValueError):collision_probability(buckets,keys)
    def test_affine_family_universal_for_all_fixed_pairs(self):
        for first,second in itertools.combinations(range(PRIME),2):self.assertLessEqual(universal_pair_collisions(first,second,4),Fraction(1,4))
    def test_adaptive_pair_can_collide_for_every_seed(self):
        for a,b in seeds():
            indices=[affine(key,a,b,4)for key in range(PRIME)]
            self.assertLess(len(set(indices)),len(indices))
    def test_universal_invalid_pair(self):
        with self.assertRaises(ValueError):universal_pair_collisions(1,1,4)
    def test_static_empty(self):
        a=StaticPerfectMap([]);self.assertEqual(a.lookup(0),(False,None));self.assertEqual(a.secondary_slots(),0)
    def test_static_colliding_first_level_and_slot_budget(self):
        a=StaticPerfectMap([(0,None),(4,'b'),(8,'c'),(12,'d')]);self.assertEqual(a.first,(1,0));self.assertEqual(a.secondary_slots(),16);self.assertEqual(a.lookup(0),(True,None))
    def test_static_nonmember_same_candidate_slot_is_rejected(self):
        a=StaticPerfectMap([(0,None),(4,'b'),(8,'c'),(12,'d')]);self.assertEqual(a.lookup(16),(False,None))
    def test_static_bounded_subset_oracle(self):
        for count in range(5):
            for keys in itertools.combinations(range(PRIME),count):
                expected={key:None if key%3==0 else key for key in keys};a=StaticPerfectMap(expected.items())
                self.assertLessEqual(a.secondary_slots(),4*len(expected))
                for key in range(PRIME):self.assertEqual(a.lookup(key),(key in expected,expected.get(key)))
    def test_static_duplicate_and_invalid_key_refused(self):
        for entries in [[(1,'a'),(1,'b')],[(17,'x')],[(True,'x')]]:
            with self.assertRaises(ValueError):StaticPerfectMap(entries)
    def test_static_lookup_outside_model_refused(self):
        with self.assertRaises(ValueError):StaticPerfectMap([]).lookup(-1)
    def test_two_cuckoo_homes_cannot_hold_three_keys(self):
        self.assertFalse(any(len(set(placement))==3 for placement in itertools.product(range(2),repeat=3)))


if __name__=='__main__':unittest.main()
