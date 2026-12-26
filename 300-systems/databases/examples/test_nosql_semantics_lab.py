from decimal import Decimal
import unittest
from nosql_semantics_lab import rollup,january_keys,object_match,Cache

class Aggregation(unittest.TestCase):
    def fixture(self):return [
        {'tenant':'a','id':'o1','status':'completed','items':[{'product':'p','quantity':2,'unit_price':'1.20'},{'product':'p','quantity':1,'unit_price':'1.20'}]},
        {'tenant':'a','id':'o2','status':'completed','items':[{'product':'p','quantity':1,'unit_price':'2.40'}]}]
    def test_revenue_and_quantity(self):
        r=rollup(self.fixture(),'a')['p'];self.assertEqual((r['quantity'],r['revenue']),(4,Decimal('6.00')))
    def test_unwound_lines_are_not_distinct_orders(self):
        self.assertEqual(rollup(self.fixture(),'a')['p']['order_count'],2)
    def test_revenue_per_order_not_per_line(self):
        self.assertEqual(rollup(self.fixture(),'a')['p']['revenue_per_order'],Decimal('3.00'))
    def test_tenant_filter(self):self.assertEqual(rollup(self.fixture(),'b'),{})
    def test_status_filter(self):
        rows=self.fixture();rows[0]['status']='pending';self.assertEqual(rollup(rows,'a')['p']['revenue'],Decimal('2.40'))
    def test_empty_array_does_not_invent_line(self):
        rows=self.fixture();rows[0]['items']=[];self.assertEqual(rollup(rows,'a')['p']['order_count'],1)
    def test_decimal_fraction_is_exact(self):
        rows=self.fixture();rows[0]['items']=[{'product':'p','quantity':3,'unit_price':'0.10'}]
        self.assertEqual(rollup(rows[:1],'a')['p']['revenue'],Decimal('0.30'))

class KeysAndArrays(unittest.TestCase):
    def test_month_end_identifier_is_retained(self):
        keys=['ORDER#2026-01-31#z','ORDER#2026-02-01#a','ORDER#2026-01-01#a']
        self.assertEqual(january_keys(keys,2026),['ORDER#2026-01-01#a','ORDER#2026-01-31#z'])
    def test_bare_inclusive_end_omits_last_day(self):
        key='ORDER#2026-01-31#z';self.assertFalse(key<='ORDER#2026-01-31')
    def test_fixed_width_dates_sort_before_ids(self):
        self.assertEqual(january_keys(['ORDER#2026-01-02#a','ORDER#2026-01-01#z'],2026)[0],'ORDER#2026-01-01#z')
    def test_other_entity_prefix_excluded(self):
        self.assertEqual(january_keys(['PROFILE#2026-01-01'],2026),[])
    def test_cross_object_false_positive(self):
        objects=[{'color':'red','size':'S'},{'color':'blue','size':'L'}]
        self.assertTrue(any(o['color']=='red' for o in objects) and any(o['size']=='L' for o in objects))
        self.assertFalse(object_match(objects,{'color':'red','size':'L'}))
    def test_same_object_conjunction(self):self.assertTrue(object_match([{'color':'red','size':'L'}],{'color':'red','size':'L'}))

class StaleFill(unittest.TestCase):
    def test_delete_then_old_fill_resurrects_stale_cache(self):
        c=Cache('old');ticket=c.begin_fill();c.write('new');c.cached=ticket[1];self.assertEqual(c.cached,'old');self.assertEqual(c.source,'new')
    def test_generation_check_rejects_old_publication(self):
        c=Cache('old');ticket=c.begin_fill();c.write('new');self.assertFalse(c.finish_fill(ticket));self.assertIsNone(c.cached)
    def test_current_fill_is_allowed(self):
        c=Cache('old');c.write('new');self.assertTrue(c.finish_fill(c.begin_fill()));self.assertEqual(c.cached,'new')
    def test_falsey_cached_value_is_present(self):
        c=Cache(0);c.finish_fill(c.begin_fill());self.assertIsNotNone(c.cached);self.assertEqual(c.cached,0)
    def test_multiple_writes_invalidate_original_fill(self):
        c=Cache('a');old=c.begin_fill();c.write('b');c.write('a');self.assertFalse(c.finish_fill(old))

if __name__=='__main__':unittest.main()
