import concurrent.futures
import sqlite3
import tempfile
import unittest
from pathlib import Path
from federation_lifecycle_lab import Directory,escape_filter

class Federation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'directory.db';self.d=Directory(self.path)
        self.d.create('t1','idp1','42','alice@example.test')
    def tearDown(self):self.tmp.cleanup()
    def test_active_login(self):
        self.assertTrue(self.d.login('s','t1','idp1','42'));self.assertTrue(self.d.allowed('s','t1'))
    def test_tenant_binding(self):
        self.assertFalse(self.d.login('s','t2','idp1','42'))
    def test_source_binding(self):
        self.assertFalse(self.d.login('s','t1','idp2','42'))
    def test_same_email_does_not_link_accounts(self):
        self.d.create('t1','idp2','42','alice@example.test')
        self.d.change('t1','idp1','42',1,False,'alice@example.test')
        self.assertFalse(self.d.login('a','t1','idp1','42'));self.assertTrue(self.d.login('b','t1','idp2','42'))
    def test_deactivation_removes_local_sessions(self):
        self.d.login('s','t1','idp1','42');self.d.change('t1','idp1','42',1,False,'alice@example.test')
        self.assertFalse(self.d.allowed('s','t1'));self.assertFalse(self.d.login('s2','t1','idp1','42'))
    def test_unknown_login_is_not_jit_reactivation(self):
        self.assertFalse(self.d.login('s','t1','idp1','unknown'))
    def test_stale_update_cannot_reactivate(self):
        self.d.change('t1','idp1','42',1,False,'alice@example.test')
        with self.assertRaises(ValueError):self.d.change('t1','idp1','42',1,True,'old@example.test')
        self.assertFalse(self.d.login('s','t1','idp1','42'))
    def test_current_update_can_reactivate_explicitly(self):
        self.d.change('t1','idp1','42',1,False,'alice@example.test')
        self.d.change('t1','idp1','42',2,True,'new@example.test')
        self.assertTrue(self.d.login('s','t1','idp1','42'))
    def test_email_change_preserves_identity(self):
        self.d.change('t1','idp1','42',1,True,'changed@example.test')
        self.assertTrue(self.d.login('s','t1','idp1','42'))
    def test_session_cannot_cross_tenant(self):
        self.d.login('s','t1','idp1','42');self.assertFalse(self.d.allowed('s','t2'))
    def test_boolean_string_is_not_boolean(self):
        with self.assertRaises(ValueError):self.d.change('t1','idp1','42',1,'false','alice@example.test')
    def test_same_version_has_one_writer(self):
        def update(i):
            try:self.d.change('t1','idp1','42',1,False,f'{i}@example.test');return True
            except ValueError:return False
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:rs=list(pool.map(update,range(5)))
        self.assertEqual(sum(rs),1)
    def test_restart_preserves_disabled_state(self):
        self.d.change('t1','idp1','42',1,False,'alice@example.test')
        self.assertFalse(Directory(self.path).login('s','t1','idp1','42'))
    def test_duplicate_identity_fails(self):
        with self.assertRaises(sqlite3.IntegrityError):self.d.create('t1','idp1','42','other@example.test')
    def test_ldap_filter_metacharacters(self):
        self.assertEqual(escape_filter('a*)(uid=*)\\\x00'),r'a\2a\29\28uid=\2a\29\5c\00')
    def test_ldap_plain_unicode_remains_text(self):
        self.assertEqual(escape_filter('Renée@example.test'),'Renée@example.test')

if __name__=='__main__':unittest.main()
