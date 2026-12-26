"""Real private SQLite schema/client overlap,not a production migration runner."""
from contextlib import closing
from pathlib import Path
import json,sqlite3,tempfile

def main():
    passed=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        passed.append(name)
    with tempfile.TemporaryDirectory(prefix='tech-version-overlap-') as directory:
        path=Path(directory)/'orders.db'
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE orders(id TEXT PRIMARY KEY,amount_minor INTEGER NOT NULL CHECK(amount_minor>=0))')
            db.execute('INSERT INTO orders VALUES(?,?)',('old',100));db.commit()
            def old_insert(identity,amount):db.execute('INSERT INTO orders(id,amount_minor) VALUES(?,?)',(identity,amount));db.commit()
            def old_read(identity):return db.execute('SELECT id,amount_minor FROM orders WHERE id=?',(identity,)).fetchone()
            check('old client operates against initial schema',old_read('old')==('old',100))
            # Fixture premise: every legacy amount is known to be USD; do not infer this in production.
            db.execute("ALTER TABLE orders ADD COLUMN currency TEXT NOT NULL DEFAULT 'USD' CHECK(length(currency)=3)");db.commit()
            old_insert('after-expand',200)
            check('explicit-column old writer survives additive schema',old_read('after-expand')==('after-expand',200))
            check('declared legacy currency default is persisted',db.execute('SELECT currency FROM orders WHERE id=?',('after-expand',)).fetchone()==('USD',))
            db.execute('INSERT INTO orders(id,amount_minor,currency) VALUES(?,?,?)',('new',300,'EUR'));db.commit()
            check('new writer can use expanded schema',db.execute('SELECT amount_minor,currency FROM orders WHERE id=?',('new',)).fetchone()==(300,'EUR'))
            check('old reader shape omits newly introduced currency semantics',old_read('new')==('new',300) and db.execute('SELECT currency FROM orders WHERE id=?',('new',)).fetchone()==('EUR',))
            # Old code that assumes SELECT * yields exactly two columns is incompatible.
            failed=False
            try:identity,amount=db.execute('SELECT * FROM orders WHERE id=?',('old',)).fetchone()
            except ValueError:failed=True
            check('additive column still breaks positional SELECT star reader',failed)
            # One transaction can roll back both module-owned tables when deliberately coordinated.
            db.execute('CREATE TABLE ledger(order_id TEXT PRIMARY KEY,amount_minor INTEGER NOT NULL)');db.commit()
            try:
                with db:
                    db.execute('INSERT INTO orders(id,amount_minor,currency) VALUES(?,?,?)',('atomic',400,'USD'))
                    db.execute('INSERT INTO ledger VALUES(?,?)',('atomic',400))
                    raise RuntimeError('before commit')
            except RuntimeError:pass
            check('single owned transaction rolls back coordinated module writes',db.execute("SELECT count(*) FROM orders WHERE id='atomic'").fetchone()[0]==0 and db.execute('SELECT count(*) FROM ledger').fetchone()[0]==0)
            db.execute('ALTER TABLE orders RENAME COLUMN amount_minor TO total_minor');db.commit()
            failed=False
            try:old_read('old')
            except sqlite3.OperationalError:failed=True
            check('contracting schema before old reader retires breaks it',failed)
            check('new explicit-column reader works after contraction',db.execute('SELECT total_minor,currency FROM orders WHERE id=?',('new',)).fetchone()==(300,'EUR'))
        with closing(sqlite3.connect(path)) as db:check('reopen retains the contracted schema and values',db.execute('SELECT total_minor,currency FROM orders WHERE id=?',('old',)).fetchone()==(100,'USD'))
    print(json.dumps({'checks':len(passed),'passed':passed,'sqlite':sqlite3.sqlite_version,'scope':'Actual private SQLite schema changes and explicitly defined old/new client statements,declared USD legacy premise,local coordinated transaction and reopening. No live rolling deployment,network API,ORM compatibility,external effect rollback,online DDL guarantee or production migration validation.'},indent=2))
if __name__=='__main__':main()
