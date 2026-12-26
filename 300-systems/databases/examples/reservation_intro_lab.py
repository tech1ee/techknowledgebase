"""Runnable SQLite inventory/receipt exercise using only the standard library.

Owns a private temporary database when executed. No payment/network/HA claim.
Amounts are integer item counts, not floating-point money.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sqlite3
import tempfile

SCHEMA='''
CREATE TABLE inventory(
 tenant TEXT NOT NULL, product TEXT NOT NULL, remaining INTEGER NOT NULL CHECK(remaining>=0),
 PRIMARY KEY(tenant,product));
CREATE TABLE reservations(
 tenant TEXT NOT NULL, operation TEXT NOT NULL, product TEXT NOT NULL,
 quantity INTEGER NOT NULL CHECK(quantity>0), PRIMARY KEY(tenant,operation),
 FOREIGN KEY(tenant,product) REFERENCES inventory(tenant,product));
'''

class SoldOut(Exception):pass


def connect(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.execute('PRAGMA foreign_keys=ON')
    assert db.execute('PRAGMA foreign_keys').fetchone()[0]==1
    return db


def reserve(path,tenant,operation,product,quantity,fail_after_debit=False):
    if type(quantity) is not int or quantity<=0:raise ValueError('quantity')
    db=connect(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        previous=db.execute('SELECT product,quantity FROM reservations WHERE tenant=? AND operation=?',
                            (tenant,operation)).fetchone()
        if previous:
            if previous!=(product,quantity):raise ValueError('operation intent changed')
            db.commit();return 'duplicate'
        r=db.execute('''UPDATE inventory SET remaining=remaining-?
            WHERE tenant=? AND product=? AND remaining>=?''',(quantity,tenant,product,quantity))
        if r.rowcount!=1:raise SoldOut()
        if fail_after_debit:raise RuntimeError('fixture failure before receipt')
        db.execute('INSERT INTO reservations VALUES (?,?,?,?)',(tenant,operation,product,quantity))
        db.commit();return 'reserved'
    except BaseException:
        db.rollback();raise
    finally:db.close()


def run():
    passed=[]
    def check(name,truth):
        assert truth,name
        passed.append(name);print('PASS',name)
    def rejects(kind,fn):
        try:fn()
        except kind:return True
        return False
    with tempfile.TemporaryDirectory(prefix='reservation-lab-') as folder:
        path=Path(folder)/'inventory.db'
        db=connect(path);db.executescript(SCHEMA)
        db.executemany('INSERT INTO inventory VALUES (?,?,?)',[('t1','p',3),('t2','p',5)])
        check('foreign keys enabled on fixture connection',db.execute('PRAGMA foreign_keys').fetchone()[0]==1)
        check('successful reservation debits and records receipt',reserve(path,'t1','a','p',1)=='reserved' and db.execute("SELECT remaining FROM inventory WHERE tenant='t1'").fetchone()[0]==2)
        check('lost acknowledgement retry does not debit twice',reserve(path,'t1','a','p',1)=='duplicate' and db.execute("SELECT remaining FROM inventory WHERE tenant='t1'").fetchone()[0]==2)
        check('same operation cannot change quantity',rejects(ValueError,lambda:reserve(path,'t1','a','p',2)))
        check('oversell is refused',rejects(SoldOut,lambda:reserve(path,'t1','too-many','p',3)))
        check('injected intermediate failure rolls back debit',rejects(RuntimeError,lambda:reserve(path,'t1','crash','p',1,True)) and db.execute("SELECT remaining FROM inventory WHERE tenant='t1'").fetchone()[0]==2)
        check('receipt absent after aborted transaction',db.execute("SELECT count(*) FROM reservations WHERE operation='crash'").fetchone()[0]==0)
        check('foreign key refuses orphan record',rejects(sqlite3.IntegrityError,lambda:db.execute("INSERT INTO reservations VALUES ('t1','orphan','unknown',1)")))
        check('check constraint refuses negative remaining',rejects(sqlite3.IntegrityError,lambda:db.execute("UPDATE inventory SET remaining=-1 WHERE tenant='t1'")))
        def attempt(i):
            try:return reserve(path,'t1',f'parallel-{i}','p',1)=='reserved'
            except SoldOut:return False
        with ThreadPoolExecutor(max_workers=8) as ex:results=list(ex.map(attempt,range(8)))
        check('eight concurrent candidates claim exactly two remaining items',sum(results)==2 and db.execute("SELECT remaining FROM inventory WHERE tenant='t1'").fetchone()[0]==0)
        check('tenant predicate preserves other inventory',db.execute("SELECT remaining FROM inventory WHERE tenant='t2'").fetchone()[0]==5)
        db.close();db=connect(path)
        check('reopening observes committed receipt and debit',db.execute("SELECT count(*) FROM reservations WHERE tenant='t1'").fetchone()[0]==3 and db.execute("SELECT remaining FROM inventory WHERE tenant='t1'").fetchone()[0]==0)
        db.execute('CREATE TABLE identifiers(code TEXT NOT NULL UNIQUE)')
        db.executemany('INSERT INTO identifiers VALUES (?)',[('00123',),('123',)])
        exact=db.execute('SELECT code FROM identifiers WHERE code=?',('123',)).fetchall()
        numeric=db.execute('SELECT code FROM identifiers WHERE CAST(code AS INTEGER)=?',(123,)).fetchall()
        check('numeric cast changes identifier equality',exact==[('123',)] and len(numeric)==2)
        db.close()
    print(json.dumps({'checks':len(passed),'passed':passed,'Python_SQLite':sqlite3.sqlite_version,'scope':'Actual local SQLite constraints, atomic debit/receipt, rollback injection, concurrent writers and reopening; default local durability settings, no crash/power-loss, network, external payment or replicated service validation.'},indent=2))

if __name__=='__main__':run()
