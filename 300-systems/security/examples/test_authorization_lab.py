import sqlite3
import unittest
from authorization_lab import User,Group,Graph,read_document,edit_document


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.g=Graph();self.alice=User('issuer-A','alice');self.bob=User('issuer-A','bob');self.team=Group('acme','editors')
        self.g.resources={'d1':'acme','d2':'other'};self.g.memberships={(self.alice,'acme'),(self.bob,'acme')}
        self.g.relations[('d1','editor')]={self.team};self.g.groups[self.team]={self.alice}
    def test_group_editor_can_edit(self):self.assertTrue(self.g.can(self.alice,'acme','d1','edit'))
    def test_membership_without_resource_relation_denies(self):self.assertFalse(self.g.can(self.bob,'acme','d1','read'))
    def test_read_role_does_not_grant_edit(self):
        self.g.relations={('d1','viewer'):{self.alice}};self.assertTrue(self.g.can(self.alice,'acme','d1','read'));self.assertFalse(self.g.can(self.alice,'acme','d1','edit'))
    def test_unknown_action_denies(self):self.assertFalse(self.g.can(self.alice,'acme','d1','delete'))
    def test_other_tenant_object_denies(self):self.assertFalse(self.g.can(self.alice,'acme','d2','read'))
    def test_same_subject_other_issuer_is_another_user(self):
        other=User('issuer-B','alice');self.g.memberships.add((other,'acme'));self.assertFalse(self.g.can(other,'acme','d1','read'))
    def test_current_membership_is_required_even_for_owner(self):
        self.g.relations[('d1','owner')]={self.alice};self.g.memberships.remove((self.alice,'acme'));self.assertFalse(self.g.can(self.alice,'acme','d1','read'))
    def test_cycles_terminate_and_do_not_invent_access(self):
        b=Group('acme','nested');self.g.groups[self.team]={b};self.g.groups[b]={self.team};self.assertFalse(self.g.can(self.alice,'acme','d1','read'))
    def test_cycle_with_a_real_membership_still_allows(self):
        self.g.groups[self.team]={self.team,self.alice};self.assertTrue(self.g.can(self.alice,'acme','d1','read'))
    def test_cross_tenant_group_does_not_bridge(self):
        wrong=Group('other','editors');self.g.groups[wrong]={self.alice};self.g.relations[('d1','editor')]={wrong};self.assertFalse(self.g.can(self.alice,'acme','d1','read'))
    def test_traversal_bound_denies_instead_of_skipping_checks(self):
        nested=Group('acme','nested');self.g.groups[self.team]={nested};self.g.groups[nested]={self.alice};self.assertFalse(self.g.can(self.alice,'acme','d1','read',max_depth=1));self.assertTrue(self.g.can(self.alice,'acme','d1','read',max_depth=2))


class SQLTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.user=User('issuer-A','alice')
        self.db.executescript("CREATE TABLE documents(id TEXT PRIMARY KEY,tenant TEXT,body TEXT); CREATE TABLE grants(issuer TEXT,subject TEXT,tenant TEXT,role TEXT); INSERT INTO documents VALUES('d1','acme','original'),('d2','other','secret'); INSERT INTO grants VALUES('issuer-A','alice','acme','editor');")
    def tearDown(self):self.db.close()
    def test_scoped_reads_include_tenant_and_current_grant(self):
        self.assertEqual(read_document(self.db,self.user,'acme','d1'),('original',));self.assertIsNone(read_document(self.db,self.user,'acme','d2'));self.assertIsNone(read_document(self.db,self.user,'other','d2'))
    def test_statement_enforces_mutation_scope(self):
        self.assertEqual(edit_document(self.db,self.user,'acme','d2','stolen'),0);self.assertEqual(edit_document(self.db,self.user,'acme','d1','new'),1)
    def test_revoked_grant_denies_later_mutation(self):
        self.db.execute('DELETE FROM grants');self.assertEqual(edit_document(self.db,self.user,'acme','d1','new'),0)
    def test_precheck_does_not_authorize_a_later_unscoped_write(self):
        cached=read_document(self.db,self.user,'acme','d1') is not None
        self.db.execute('DELETE FROM grants')
        if cached:self.db.execute("UPDATE documents SET body='unsafe' WHERE id='d1'")
        self.assertEqual(self.db.execute("SELECT body FROM documents WHERE id='d1'").fetchone(),('unsafe',))
    def test_issuer_is_not_dropped_in_data_layer(self):self.assertIsNone(read_document(self.db,User('issuer-B','alice'),'acme','d1'))
    def test_sql_looking_id_remains_a_value(self):self.assertIsNone(read_document(self.db,self.user,'acme',"d1' OR 1=1 --"))


if __name__=='__main__':unittest.main()
