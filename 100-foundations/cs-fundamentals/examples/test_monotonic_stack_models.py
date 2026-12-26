import itertools
import unittest
import monotonic_stack_models as m


def arrays(alphabet,limit):return(a for n in range(limit+1)for a in itertools.product(alphabet,repeat=n))
def ranges(n):return((i,j)for i in range(n)for j in range(i+1,n+1))


class Stacks(unittest.TestCase):
    def test_all_neighbour_relations(self):
        predicates={'>':lambda a,b:a>b,'>=':lambda a,b:a>=b,'<':lambda a,b:a<b,'<=':lambda a,b:a<=b}
        for a in arrays((-1,0,2),6):
            for side,pred in itertools.product(('next','previous'),predicates):
                expected=[]
                for i in range(len(a)):
                    scan=range(i+1,len(a))if side=='next'else range(i-1,-1,-1)
                    expected.append(next((j for j in scan if predicates[pred](a[j],a[i])),None))
                self.assertEqual(m.neighbours(a,side,pred),expected)

    def test_forward_reverse_and_certificates(self):
        for a in arrays((-1,0,2),5):
            for equal in (False,True):
                result,events=m.forward_greater(a,equal,True)
                self.assertEqual(result,m.neighbours(a,relation='>='if equal else '>'))
                popped=set()
                for i,removed,stack in events:
                    self.assertTrue(all(x<y for x,y in zip(stack,stack[1:])))
                    self.assertTrue(all(a[x]>a[y]if equal else a[x]>=a[y]for x,y in zip(stack,stack[1:])))
                    for j in removed:self.assertNotIn(j,popped);popped.add(j);self.assertEqual(result[j],i)
                self.assertLessEqual(len(popped),len(a))

    def test_equal_does_not_mean_strict(self):
        self.assertEqual(m.neighbours([2,2,3]),[2,2,None])
        self.assertEqual(m.neighbours([2,2,3],relation='>='),[1,2,None])
        self.assertEqual(m.forward_greater([2,2,2]),[None,None,None])

    def test_index_and_value_absence(self):
        self.assertEqual(m.neighbours([-2,-1]),[1,None])
        self.assertEqual(m.neighbours([2,1,2,4,3]),[3,2,3,None,None])

    def test_temperature_distances(self):
        for a in arrays((0,1,2),5):
            expected=[next((j-i for j in range(i+1,len(a))if a[j]>a[i]),0)for i in range(len(a))]
            self.assertEqual(m.daily_temperatures(a),expected)
        self.assertEqual(m.daily_temperatures([23,24,22,25,21,20,26]),[1,2,1,3,2,1,0])

    def test_circular_oracle(self):
        for a in arrays((-1,0,2),6):
            expected=[next(((i+d)%len(a)for d in range(1,len(a))if a[(i+d)%len(a)]>a[i]),None)for i in range(len(a))]
            self.assertEqual(m.circular_greater(a),expected)

    def test_histogram_interval_oracle_and_witness(self):
        for a in arrays((0,1,3),7):
            expected=max((min(a[i:j])*(j-i)for i,j in ranges(len(a))),default=0)
            r=m.histogram_rectangle(a);self.assertEqual(r.area,expected)
            self.assertTrue(0<=r.left<=r.right<=len(a))
            if r.area:
                self.assertTrue(r.left<=r.anchor<r.right)
                self.assertEqual(a[r.anchor],r.height)
                self.assertTrue(all(h>=r.height for h in a[r.left:r.right]))
                self.assertEqual(r.area,r.height*(r.right-r.left))

    def test_histogram_zero_and_empty(self):
        self.assertEqual(m.histogram_rectangle([]),m.Rectangle(0,0,0,0,None))
        self.assertEqual(m.histogram_rectangle([0,0]).area,0)

    def test_histogram_equal_boundary(self):
        self.assertEqual(m.histogram_rectangle([2,2,1]).area,4)
        self.assertEqual(m.histogram_rectangle([2,2]).area,4)

    def test_histogram_end_completion(self):
        self.assertEqual(m.histogram_rectangle([1,2,3,4]).area,6)
        self.assertEqual(m.histogram_rectangle([2,1,5,6,2,3]),m.Rectangle(10,2,4,5,2))

    def test_water_column_oracle(self):
        for a in arrays((0,1,3),7):
            expected=sum(min(max(a[:i+1]),max(a[i:]))-a[i]for i in range(len(a)))
            self.assertEqual(m.trap_layers(a),expected)

    def test_water_original_and_wide(self):
        self.assertEqual(m.trap_layers([0,1,0,2,1,0,1,3,2,1,2,1]),6)
        self.assertEqual(m.trap_layers([2**31-1,0,0,2**31-1]),4294967294)

    def test_stock_oracle_and_partition(self):
        for a in arrays((-1,0,2),6):
            stock=m.StockSpanner()
            for i,value in enumerate(a):
                previous=next((j for j in range(i-1,-1,-1)if a[j]>value),-1)
                self.assertEqual(stock.next(value),i-previous)
                self.assertTrue(all(p>q for (p,_),(q,_)in zip(stock.stack,stock.stack[1:])))
                self.assertEqual(sum(span for _,span in stock.stack),i+1)
                self.assertLessEqual(stock.total_pops,i+1)

    def test_stock_equal_occurrences(self):
        stock=m.StockSpanner();self.assertEqual([stock.next(7)for _ in range(6)],[1,2,3,4,5,6])

    def test_stock_latency_and_retention(self):
        stock=m.StockSpanner()
        for value in range(100,0,-1):stock.next(value)
        self.assertEqual(len(stock.stack),100)
        self.assertEqual(stock.next(200),101)
        self.assertEqual(stock.last_pops,100)
        self.assertEqual(len(stock.stack),1)

    def test_stock_invalid_atomic(self):
        stock=m.StockSpanner();stock.next(7);before=(stock.stack.copy(),stock.seen,stock.total_pops)
        for bad in (True,1.5,float('nan')):
            with self.assertRaises(ValueError):stock.next(bad)
            self.assertEqual((stock.stack,stock.seen,stock.total_pops),before)

    def test_contributions_sum_and_count(self):
        for a in arrays((-1,0,2),6):
            expected=sum(min(a[i:j])for i,j in ranges(len(a)))
            self.assertEqual(m.sum_subarray_minima(a),expected)
            self.assertEqual(sum(c.count for c in m.minimum_contributions(a)),len(a)*(len(a)+1)//2)

    def test_every_interval_has_one_owner(self):
        for a in arrays((-1,0,2),5):
            cs=m.minimum_contributions(a)
            for left,right in ranges(len(a)):
                owner=max(i for i in range(left,right)if a[i]==min(a[left:right]))
                owners=[c.index for c in cs if c.left<left<=c.index<right<=c.right]
                self.assertEqual(owners,[owner])

    def test_symmetric_strict_ties_overcount(self):
        a=[2,2];previous=m.neighbours(a,'previous','<');following=m.neighbours(a,'next','<')
        wrong=sum(a[i]*(i-(-1 if previous[i]is None else previous[i]))*((len(a)if following[i]is None else following[i])-i)for i in range(len(a)))
        self.assertEqual(wrong,8);self.assertEqual(m.sum_subarray_minima(a),6)

    def test_cartesian_inorder_heap_and_links(self):
        for a in arrays((-1,0,2),6):
            tree=m.cartesian_tree(a);seen=[]
            def walk(i):
                if i is None:return
                for child in (tree.left[i],tree.right[i]):
                    if child is not None:
                        self.assertEqual(tree.parent[child],i)
                        self.assertLess((a[i],i),(a[child],child))
                walk(tree.left[i]);seen.append(i);walk(tree.right[i])
            walk(tree.root);self.assertEqual(seen,list(range(len(a))))
            if a:self.assertIsNone(tree.parent[tree.root])

    def test_cartesian_rmq(self):
        for a in arrays((-1,0,2),5):
            tree=m.cartesian_tree(a)
            for left,right in ranges(len(a)):
                self.assertEqual(m.tree_rmq(tree,left,right-1),min(range(left,right),key=lambda i:(a[i],i)))
        with self.assertRaises(ValueError):m.tree_rmq(m.cartesian_tree([]),0,0)

    def test_reused_reviewed_implementations(self):
        a=[2,1,2,4,3]
        self.assertEqual(m.reviewed_next_greater(a),[-1 if j is None else j for j in m.neighbours(a)])
        self.assertEqual(m.reviewed_histogram([2,1,5,6,2,3]),m.histogram_rectangle([2,1,5,6,2,3]).area)

    def test_invalid_domains(self):
        for fn in (m.histogram_rectangle,m.trap_layers):
            with self.assertRaises(ValueError):fn([-1])
        for args in (([1],'wrong','>'),([1],'next','?'),([True],'next','>')):
            with self.assertRaises(ValueError):m.neighbours(*args)

    def test_readonly_and_arbitrary_integers(self):
        a=[2,1,5,6,2,3];before=a.copy();m.histogram_rectangle(a);m.neighbours(a);m.cartesian_tree(a);self.assertEqual(a,before)
        huge=1<<200;self.assertEqual(m.histogram_rectangle([huge,huge]).area,2*huge)
        self.assertEqual(m.sum_subarray_minima([-huge,-huge]),-3*huge)


if __name__=='__main__':unittest.main()
