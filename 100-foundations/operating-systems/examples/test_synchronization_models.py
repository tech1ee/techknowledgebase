import unittest
from synchronization_models import wait_cycle,ordered_locks,PermitPool,pop_action,push_action

class Dependencies(unittest.TestCase):
    def test_empty(self):self.assertEqual(wait_cycle({}),())
    def test_chain_progress_owner(self):self.assertEqual(wait_cycle({'A':'B','B':'C'}),())
    def test_two_cycle(self):self.assertEqual(wait_cycle({'A':'B','B':'A'}),('A','B','A'))
    def test_three_cycle(self):self.assertEqual(wait_cycle({'A':'B','B':'C','C':'A'}),('A','B','C','A'))
    def test_self_wait(self):self.assertEqual(wait_cycle({'A':'A'}),('A','A'))
    def test_tail_into_cycle(self):self.assertEqual(wait_cycle({'X':'A','A':'B','B':'A'}),('A','B','A'))
    def test_disconnected_cycle(self):self.assertTrue(wait_cycle({'X':'Y','A':'B','B':'A'}))
    def test_shared_owner_not_cycle(self):self.assertEqual(wait_cycle({'A':'C','B':'C'}),())
    def test_invalid_owner(self):
        with self.assertRaises(ValueError):wait_cycle({'A':None})
    def test_order_independent_of_direction(self):self.assertEqual(ordered_locks(9,2),ordered_locks(2,9))
    def test_alias_locks_once(self):self.assertEqual(ordered_locks(2,2),(2,))
    def test_order_invalid(self):
        with self.assertRaises(ValueError):ordered_locks(-1,2)

class Permits(unittest.TestCase):
    def test_capacity(self):self.assertEqual(PermitPool(2).available,2)
    def test_exhaustion(self):
        p=PermitPool(2);p.acquire();p.acquire();self.assertIsNone(p.acquire());self.assertEqual(p.available,0)
    def test_return(self):
        p=PermitPool(1);token=p.acquire();p.release(token);self.assertEqual(p.available,1)
    def test_double_return(self):
        p=PermitPool(1);token=p.acquire();p.release(token)
        with self.assertRaises(ValueError):p.release(token)
    def test_wrong_pool(self):
        a=PermitPool(1);b=PermitPool(1);token=a.acquire()
        with self.assertRaises(ValueError):b.release(token)
    def test_close_rejects_new(self):
        p=PermitPool(1);p.close();self.assertIsNone(p.acquire())
    def test_close_allows_return(self):
        p=PermitPool(1);token=p.acquire();p.close();p.release(token);self.assertEqual(p.available,1)
    def test_new_lease_not_old_lease(self):
        p=PermitPool(1);old=p.acquire();p.release(old);new=p.acquire();self.assertNotEqual(old,new)
        with self.assertRaises(ValueError):p.release(old)
    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):PermitPool(True)

class Predicates(unittest.TestCase):
    def test_open_empty_waits(self):self.assertEqual(pop_action(0,False),'wait')
    def test_existing_data_no_notification_required(self):self.assertEqual(pop_action(1,False),'take')
    def test_closed_data_drains(self):self.assertEqual(pop_action(1,True),'take')
    def test_closed_empty_finishes(self):self.assertEqual(pop_action(0,True),'drained')
    def test_open_space(self):self.assertEqual(push_action(0,2,False),'put')
    def test_open_full_waits(self):self.assertEqual(push_action(2,2,False),'wait')
    def test_closed_space_rejects(self):self.assertEqual(push_action(0,2,True),'reject')
    def test_closed_full_rejects(self):self.assertEqual(push_action(2,2,True),'reject')
    def test_invalid_count(self):
        with self.assertRaises(ValueError):push_action(3,2,False)
    def test_invalid_close(self):
        with self.assertRaises(ValueError):pop_action(0,1)

if __name__=='__main__':unittest.main()
