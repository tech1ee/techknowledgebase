import unittest
from module_boundary_lab import inspect
PUBLIC={'orders':{'app.orders.api','app.orders.events'},'inventory':{'app.inventory.api'},'notifications':{'app.notifications.api'}}
ALLOW={'orders':{'inventory'},'inventory':set(),'notifications':{'orders'}}
class Boundaries(unittest.TestCase):
    def check_source(self,text):return inspect({'app.orders.service':text},PUBLIC,ALLOW)[0]
    def kinds(self,text):return {x[2] for x in self.check_source(text)}
    def test_public_import(self):self.assertEqual(self.check_source('import app.inventory.api'),[])
    def test_public_from(self):self.assertEqual(self.check_source('from app.inventory.api import reserve'),[])
    def test_own_private_is_local(self):self.assertEqual(self.check_source('from app.orders._tables import save'),[])
    def test_other_private_refused(self):self.assertIn('private_import',self.kinds('from app.inventory._tables import save'))
    def test_relative_public(self):self.assertEqual(self.check_source('from ..inventory.api import reserve'),[])
    def test_relative_private(self):self.assertIn('private_import',self.kinds('from ..inventory import _tables'))
    def test_package_export_public(self):self.assertEqual(self.check_source('from app.inventory import api'),[])
    def test_bare_owner_is_not_declared_api(self):self.assertIn('private_import',self.kinds('import app.inventory'))
    def test_wildcard_refused(self):self.assertIn('wildcard',self.kinds('from app.inventory.api import *'))
    def test_external_import_is_outside_rule(self):self.assertEqual(self.check_source('import json'),[])
    def test_unapproved_dependency(self):self.assertIn('forbidden_dependency',self.kinds('from app.notifications.api import send'))
    def test_similar_namespace_is_not_inventory(self):self.assertIn('unknown_owner',self.kinds('import app.inventory2.api'))
    def test_dynamic_import_needs_review(self):self.assertIn('dynamic_import_review',self.kinds("__import__('app.inventory._tables')"))
    def test_importlib_needs_review(self):self.assertIn('dynamic_import_review',self.kinds("importlib.import_module('app.inventory._tables')"))
    def test_syntax_failure_is_reported(self):self.assertIn('syntax',self.kinds('from ???'))
    def test_invalid_relative_import(self):self.assertIn('invalid_relative',self.kinds('from ....inventory import api'))
    def test_cycle_detected_even_for_public_apis(self):
        issues,edges=inspect({'app.orders.service':'from app.inventory.api import stock','app.inventory.service':'from app.orders.api import reserve'},PUBLIC,{'orders':{'inventory'},'inventory':{'orders'}})
        self.assertIn(('<graph>',0,'cycle'),issues);self.assertEqual(edges,{('orders','inventory'),('inventory','orders')})
    def test_repeated_import_has_one_graph_edge(self):
        issues,edges=inspect({'app.orders.service':'import app.inventory.api\nfrom app.inventory.api import stock'},PUBLIC,ALLOW);self.assertFalse(issues);self.assertEqual(len(edges),1)
if __name__=='__main__':unittest.main()
