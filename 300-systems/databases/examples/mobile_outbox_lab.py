"""Two separate local SQLite authorities, not a network sync SDK.

Only note-body edits are modeled. No deletes,attachments,worker leasing,encryption,
authentication,provider calls or mobile background scheduler are implemented.
"""
import sqlite3
from dataclasses import dataclass

@dataclass(frozen=True)
class Edit:
    operation:str
    tenant:str
    note:str
    local_version:int
    base_version:int
    body:str

class Client:
    def __init__(self,path):
        self.path=path
        with self.db() as c:c.executescript('''
        CREATE TABLE IF NOT EXISTS notes(tenant TEXT,id TEXT,body TEXT,local_version INTEGER,server_version INTEGER,PRIMARY KEY(tenant,id));
        CREATE TABLE IF NOT EXISTS outbox(operation TEXT PRIMARY KEY,tenant TEXT,note TEXT,local_version INTEGER,base_version INTEGER,body TEXT,state TEXT DEFAULT 'pending');
        ''')
    def db(self):return sqlite3.connect(self.path,timeout=5)
    def edit(self,operation,tenant,note,body,fail=False):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT local_version,server_version FROM notes WHERE tenant=? AND id=?',(tenant,note)).fetchone()
            local,base=(row[0]+1,row[1]) if row else (1,0)
            c.execute('INSERT INTO notes VALUES (?,?,?,?,?) ON CONFLICT(tenant,id) DO UPDATE SET body=excluded.body,local_version=excluded.local_version',(tenant,note,body,local,base))
            if fail:raise RuntimeError('before outbox insertion')
            c.execute('INSERT INTO outbox(operation,tenant,note,local_version,base_version,body) VALUES (?,?,?,?,?,?)',(operation,tenant,note,local,base,body))
    def operation(self,op):
        with self.db() as c:
            row=c.execute('SELECT operation,tenant,note,local_version,base_version,body FROM outbox WHERE operation=?',(op,)).fetchone()
            if row is None:raise KeyError(op)
            return Edit(*row)
    def decision(self,op,status,server_version):
        if status not in ('accepted','conflict') or type(server_version) is not int or server_version<0:raise ValueError('decision')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE');edit=c.execute('SELECT tenant,note FROM outbox WHERE operation=?',(op,)).fetchone()
            if edit is None:raise KeyError(op)
            c.execute('UPDATE outbox SET state=? WHERE operation=?',('accepted' if status=='accepted' else 'rejected',op))
            if status=='accepted':c.execute('UPDATE notes SET server_version=max(server_version,?) WHERE tenant=? AND id=?',(server_version,*edit))
    def read(self,tenant,note):
        with self.db() as c:
            row=c.execute('SELECT body,local_version,server_version FROM notes WHERE tenant=? AND id=?',(tenant,note)).fetchone()
            pending=c.execute("SELECT count(*) FROM outbox WHERE tenant=? AND note=? AND state='pending'",(tenant,note)).fetchone()[0]
            conflict=c.execute("SELECT count(*) FROM outbox WHERE tenant=? AND note=? AND state='rejected'",(tenant,note)).fetchone()[0]
            return None if row is None else {'body':row[0],'local':row[1],'server':row[2],'pending':pending,'conflicts':conflict}

class Server:
    def __init__(self,path):
        self.path=path
        with self.db() as c:c.executescript('''
        CREATE TABLE IF NOT EXISTS notes(tenant TEXT,id TEXT,body TEXT,version INTEGER,PRIMARY KEY(tenant,id));
        CREATE TABLE IF NOT EXISTS receipts(operation TEXT PRIMARY KEY,tenant TEXT,note TEXT,base_version INTEGER,body TEXT,status TEXT,version INTEGER);
        ''')
    def db(self):return sqlite3.connect(self.path,timeout=5)
    def apply(self,edit,authorized_tenant):
        if edit.tenant!=authorized_tenant:raise PermissionError('tenant')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            old=c.execute('SELECT tenant,note,base_version,body,status,version FROM receipts WHERE operation=?',(edit.operation,)).fetchone()
            intent=(edit.tenant,edit.note,edit.base_version,edit.body)
            if old:
                if tuple(old[:4])!=intent:raise ValueError('operation intent changed')
                return old[4],old[5]
            row=c.execute('SELECT version FROM notes WHERE tenant=? AND id=?',(edit.tenant,edit.note)).fetchone();version=row[0] if row else 0
            status='accepted' if edit.base_version==version else 'conflict'
            if status=='accepted':
                version+=1;c.execute('INSERT INTO notes VALUES (?,?,?,?) ON CONFLICT(tenant,id) DO UPDATE SET body=excluded.body,version=excluded.version',(edit.tenant,edit.note,edit.body,version))
            c.execute('INSERT INTO receipts VALUES (?,?,?,?,?,?,?)',(edit.operation,*intent,status,version))
            return status,version
