from collections import deque
import itertools
import queue
import unittest
from stacks_queues import (balanced_brackets, MinStack, TwoStackQueue,
    next_greater_indices, daily_temperatures, largest_rectangle, sliding_maximum)


class LibraryContracts(unittest.TestCase):
    def test_list_stack_order(self):
        values=[1,2,3]; self.assertEqual([values.pop(),values.pop(),values.pop()],[3,2,1])
    def test_deque_fifo_order(self):
        values=deque([1,2,3]); self.assertEqual([values.popleft(),values.popleft(),values.popleft()],[1,2,3])
    def test_bounded_deque_discards_oldest(self):
        values=deque([1,2],maxlen=2); values.append(3); self.assertEqual(list(values),[2,3])
    def test_bounded_queue_rejects_instead_of_discards(self):
        values=queue.Queue(maxsize=2); values.put_nowait(1); values.put_nowait(2)
        with self.assertRaises(queue.Full):values.put_nowait(3)
        self.assertEqual([values.get_nowait(),values.get_nowait()],[1,2])
        values.task_done(); values.task_done(); values.join()
    def test_queue_graceful_shutdown_rejects_new_admission(self):
        values=queue.Queue(); values.put_nowait(1); values.shutdown(immediate=False)
        with self.assertRaises(queue.ShutDown):values.put_nowait(2)
        self.assertEqual(values.get_nowait(),1); values.task_done(); values.join()
        with self.assertRaises(queue.ShutDown):values.get_nowait()
    def test_queue_task_accounting_separate_from_removal(self):
        values=queue.Queue(); values.put_nowait(1); self.assertEqual(values.get_nowait(),1)
        self.assertEqual(values.unfinished_tasks,1); values.task_done(); self.assertEqual(values.unfinished_tasks,0)
        with self.assertRaises(ValueError):values.task_done()
    def test_deque_empty_refusal(self):
        with self.assertRaises(IndexError):deque().popleft()


class PatternContracts(unittest.TestCase):
    def test_bracket_examples(self):self.assertTrue(balanced_brackets('{[]}'));self.assertFalse(balanced_brackets('([)]'))
    def test_bracket_empty_and_policy(self):
        self.assertTrue(balanced_brackets('')); self.assertFalse(balanced_brackets('x(y)')); self.assertTrue(balanced_brackets('x(y)',ignore_other=True))
    def test_bracket_reduction_oracle(self):
        for n in range(6):
            for symbols in itertools.product('()[]',repeat=n):
                text=''.join(symbols); reduced=text
                while True:
                    new=reduced.replace('()','').replace('[]','')
                    if new==reduced:break
                    reduced=new
                self.assertEqual(balanced_brackets(text),reduced=='')
    def test_minimum_duplicates(self):
        a=MinStack()
        for value in [2,1,1]:a.push(value)
        self.assertEqual(a.pop(),1); self.assertEqual(a.minimum(),1); a.pop(); self.assertEqual(a.minimum(),2)
    def test_minimum_empty(self):
        a=MinStack()
        for operation in [a.pop,a.top,a.minimum]:
            with self.assertRaises(IndexError):operation()
    def test_minimum_bounded_sequence_oracle(self):
        for trace in itertools.product(range(4),repeat=5):
            a=MinStack(); expected=[]
            for operation in trace:
                if operation<3:a.push(operation-1); expected.append(operation-1)
                elif expected:self.assertEqual(a.pop(),expected.pop())
                else:
                    with self.assertRaises(IndexError):a.pop()
                if expected:self.assertEqual(a.minimum(),min(expected)); self.assertEqual(a.top(),expected[-1])
    def test_two_stack_interleaving(self):
        a=TwoStackQueue()
        for value in [1,2,3]:a.add(value)
        self.assertEqual(a.peek(),1); a.add(4); self.assertEqual(a.snapshot(),[1,2,3,4]); self.assertEqual(a.moved,3)
    def test_two_stack_nullable(self):
        a=TwoStackQueue(); a.add(None); self.assertIsNone(a.remove())
        with self.assertRaises(IndexError):a.remove()
    def test_two_stack_bounded_queue_oracle(self):
        for trace in itertools.product(range(3),repeat=6):
            a=TwoStackQueue(); expected=deque(); added=0
            for step,operation in enumerate(trace):
                if operation==0:a.add(step); expected.append(step); added+=1
                elif operation==1:
                    if expected:self.assertEqual(a.remove(),expected.popleft())
                    else:
                        with self.assertRaises(IndexError):a.remove()
                elif expected:self.assertEqual(a.peek(),expected[0])
                else:
                    with self.assertRaises(IndexError):a.peek()
                self.assertEqual(a.snapshot(),list(expected)); self.assertLessEqual(a.moved,added)
    def test_next_greater_negative_value_sentinel(self):self.assertEqual(next_greater_indices([-2,-1]),[1,-1])
    def test_next_greater_equal_values(self):self.assertEqual(next_greater_indices([2,2,3]),[2,2,-1])
    def test_next_greater_empty(self):self.assertEqual(next_greater_indices([]),[])
    def test_next_greater_bounded_scan_oracle(self):
        for n in range(7):
            for values in itertools.product(range(-1,2),repeat=n):
                expected=[next((j for j in range(i+1,n)if values[j]>values[i]),-1)for i in range(n)]
                self.assertEqual(next_greater_indices(values),expected)
    def test_temperature_distances(self):self.assertEqual(daily_temperatures([73,74,75,71,69,72,76,73]),[1,1,4,2,1,1,0,0])
    def test_temperature_equal_is_not_warmer(self):self.assertEqual(daily_temperatures([2,2,1]),[0,0,0])
    def test_rectangle_examples(self):self.assertEqual(largest_rectangle([2,1,5,6,2,3]),10)
    def test_rectangle_end_flush(self):self.assertEqual(largest_rectangle([1,2,3]),4)
    def test_rectangle_empty_zero_and_equal(self):
        self.assertEqual(largest_rectangle([]),0);self.assertEqual(largest_rectangle([0,0]),0);self.assertEqual(largest_rectangle([2,2,2]),6)
    def test_rectangle_large_integer(self):self.assertEqual(largest_rectangle([2**31-1]*2),4294967294)
    def test_rectangle_invalid_height(self):
        with self.assertRaises(ValueError):largest_rectangle([1,-1])
    def test_rectangle_bounded_interval_oracle(self):
        for n in range(7):
            for values in itertools.product(range(3),repeat=n):
                expected=max((min(values[l:r])*(r-l)for l in range(n)for r in range(l+1,n+1)),default=0)
                self.assertEqual(largest_rectangle(values),expected)
    def test_window_maximum_worked(self):self.assertEqual(sliding_maximum([1,3,-1,-3,5,3,6,7],3),[3,3,5,5,6,7])
    def test_window_maximum_equal_negative(self):self.assertEqual(sliding_maximum([-2,-2,-3],2),[-2,-2])
    def test_window_maximum_invalid_width(self):
        for values,width in [([],1),([1],0),([1],2),([1],True)]:
            with self.assertRaises(ValueError):sliding_maximum(values,width)
    def test_window_maximum_bounded_direct_oracle(self):
        for n in range(1,6):
            for values in itertools.product(range(-1,2),repeat=n):
                for width in range(1,n+1):self.assertEqual(sliding_maximum(values,width),[max(values[i:i+width])for i in range(n-width+1)])


if __name__=='__main__':unittest.main()
