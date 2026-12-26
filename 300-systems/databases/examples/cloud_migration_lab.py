"""Owned-file CDC teaching model; not DMS or a distributed cutover coordinator."""
from dataclasses import dataclass
from contextlib import closing, contextmanager
from decimal import Decimal
import json
import sqlite3

@contextmanager
def owned_connection(path):
    with closing(sqlite3.connect(path)) as db:
        with db:
            yield db

@dataclass(frozen=True)
class Change:
    position: int
    tenant: str
    key: str
    value: str | None

class Source:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS control(id INTEGER PRIMARY KEY CHECK(id=1), frozen INTEGER NOT NULL);
            INSERT OR IGNORE INTO control VALUES(1,0);
            CREATE TABLE IF NOT EXISTS rows(tenant TEXT, key TEXT, value TEXT NOT NULL, PRIMARY KEY(tenant,key));
            CREATE TABLE IF NOT EXISTS changes(position INTEGER PRIMARY KEY AUTOINCREMENT,tenant TEXT,key TEXT,value TEXT);
            ''')
    def connect(self):
        return owned_connection(self.path)
    def write(self, tenant, key, value):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT frozen FROM control').fetchone()[0]:
                raise RuntimeError('source writes fenced in this fixture')
            if value is None:
                db.execute('DELETE FROM rows WHERE tenant=? AND key=?',(tenant,key))
            else:
                db.execute('INSERT INTO rows VALUES(?,?,?) ON CONFLICT(tenant,key) DO UPDATE SET value=excluded.value',(tenant,key,value))
            cursor=db.execute('INSERT INTO changes(tenant,key,value) VALUES(?,?,?)',(tenant,key,value))
            return Change(cursor.lastrowid,tenant,key,value)
    def freeze(self):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE control SET frozen=1')
            return db.execute('SELECT COALESCE(MAX(position),0) FROM changes').fetchone()[0]
    def state(self):
        with self.connect() as db:
            frozen=bool(db.execute('SELECT frozen FROM control').fetchone()[0])
            position=db.execute('SELECT COALESCE(MAX(position),0) FROM changes').fetchone()[0]
            return frozen,position,db.execute('SELECT tenant,key,value FROM rows ORDER BY tenant,key').fetchall()

class Target:
    def __init__(self,path):
        self.path=path
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS applied(position INTEGER PRIMARY KEY,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS rows(tenant TEXT,key TEXT,value TEXT NOT NULL,PRIMARY KEY(tenant,key));
            ''')
    def connect(self):
        return owned_connection(self.path)
    def apply(self,change, fail_before_receipt=False):
        payload=json.dumps([change.tenant,change.key,change.value],ensure_ascii=False,separators=(',',':'))
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            prior=db.execute('SELECT payload FROM applied WHERE position=?',(change.position,)).fetchone()
            if prior:
                if prior[0]!=payload:raise ValueError('position reused with different change')
                return
            last=db.execute('SELECT COALESCE(MAX(position),0) FROM applied').fetchone()[0]
            if change.position!=last+1:raise ValueError('CDC gap or invalid position')
            if change.value is None:
                db.execute('DELETE FROM rows WHERE tenant=? AND key=?',(change.tenant,change.key))
            else:
                db.execute('INSERT INTO rows VALUES(?,?,?) ON CONFLICT(tenant,key) DO UPDATE SET value=excluded.value',(change.tenant,change.key,change.value))
            if fail_before_receipt:raise RuntimeError('injected crash before transaction commit')
            db.execute('INSERT INTO applied VALUES(?,?)',(change.position,payload))
    def state(self):
        with self.connect() as db:
            return (db.execute('SELECT COALESCE(MAX(position),0) FROM applied').fetchone()[0],
                    db.execute('SELECT tenant,key,value FROM rows ORDER BY tenant,key').fetchall())

def cutover_problem(source,target,*,compatibility_checked=False):
    """Data-readiness predicate only; does not switch real applications or credentials."""
    frozen,barrier,source_rows=source.state()
    position,target_rows=target.state()
    if not frozen:return 'source_writable'
    if position!=barrier:return 'position_mismatch'
    if source_rows!=target_rows:return 'row_mismatch'
    if not compatibility_checked:return 'compatibility_unverified'
    return None

def number(value):
    x=Decimal(value)
    if not x.is_finite() or x<0:raise ValueError('finite nonnegative decimal required')
    return x

def compute_cost(samples,rate_per_unit_hour):
    """Integrate contiguous [start_seconds,end_seconds,actual_billed_units] samples.

    Rates are caller-supplied illustrative quotes. Storage, I/O, tax, etc. are separate.
    A zero sample means genuinely paused billed compute, not merely zero requests.
    """
    rate=number(rate_per_unit_hour);total=Decimal(0);end=Decimal(0)
    for start,stop,units in samples:
        start,stop,units=map(number,(start,stop,units))
        if start!=end or stop<=start:raise ValueError('ordered contiguous positive intervals required')
        total+=(stop-start)*units*rate/Decimal(3600)
        end=stop
    return total

def connection_budget(app_instances,pool_size,server_limit,reserved):
    xs=(app_instances,pool_size,server_limit,reserved)
    if any(type(x) is not int or x<0 for x in xs) or reserved>server_limit:
        raise ValueError('nonnegative integer budget required')
    return app_instances*pool_size<=server_limit-reserved
