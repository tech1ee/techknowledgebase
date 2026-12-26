"""Local provisioning/SSO state model, not a SCIM server or SAML parser.

Only the trusted provisioning adapter supplies tenant/source/source_id and
expected version. A signed login assertion cannot activate a disabled account.
"""
import sqlite3


def escape_filter(value):
    """RFC4515 escaping for a text assertion value, not a complete LDAP query."""
    return ''.join({'*':r'\2a','(':r'\28',')':r'\29','\\':r'\5c','\x00':r'\00'}.get(c,c) for c in value)


class Directory:
    def __init__(self,path):
        self.path=path
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS people(
              tenant TEXT,source TEXT,source_id TEXT,active INTEGER,
              version INTEGER,email TEXT,PRIMARY KEY(tenant,source,source_id));
            CREATE TABLE IF NOT EXISTS sessions(
              id TEXT PRIMARY KEY,tenant TEXT,source TEXT,source_id TEXT);
            ''')

    def connect(self):return sqlite3.connect(self.path,timeout=5)

    def create(self,tenant,source,source_id,email):
        # Stable source ID is scoped to authenticated source and tenant, not email.
        with self.connect() as db:
            db.execute('INSERT INTO people VALUES (?,?,?,1,1,?)',(tenant,source,source_id,email))

    def change(self,tenant,source,source_id,expected_version,active,email):
        if type(active) is not bool:raise ValueError('active must be boolean')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            r=db.execute('''UPDATE people SET active=?,email=?,version=version+1
                WHERE tenant=? AND source=? AND source_id=? AND version=?''',
                (active,email,tenant,source,source_id,expected_version))
            if r.rowcount!=1:raise ValueError('stale or missing')
            if not active:
                db.execute('DELETE FROM sessions WHERE tenant=? AND source=? AND source_id=?',
                           (tenant,source,source_id))

    def login(self,session,tenant,source,source_id):
        # Assumes the adapter already verified the protocol proof and bindings.
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT active FROM people WHERE tenant=? AND source=? AND source_id=?',
                           (tenant,source,source_id)).fetchone()
            if row is None or row[0]!=1:return False
            db.execute('INSERT INTO sessions VALUES (?,?,?,?)',(session,tenant,source,source_id))
        return True

    def allowed(self,session,tenant):
        with self.connect() as db:
            return bool(db.execute('''SELECT 1 FROM sessions s JOIN people p
                ON s.tenant=p.tenant AND s.source=p.source AND s.source_id=p.source_id
                WHERE s.id=? AND s.tenant=? AND p.active=1''',(session,tenant)).fetchone())
