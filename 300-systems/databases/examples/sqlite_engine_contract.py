"""Actual SQLite engine behavior on private files; no benchmark or crash claim."""
import json
from pathlib import Path
import sqlite3
import tempfile


def main():
    passed=[]
    def check(name,truth):
        assert truth,name
        passed.append(name);print('PASS',name)
    def error(db,statement,name):
        try:db.execute(statement)
        except sqlite3.OperationalError as e:
            check(name,e.sqlite_errorname in ('SQLITE_BUSY','SQLITE_BUSY_SNAPSHOT'))
            return e.sqlite_errorname
        raise AssertionError('expected refusal: '+name)
    with tempfile.TemporaryDirectory(prefix='sqlite-engine-lab-') as folder:
        path=Path(folder)/'state.db'
        a=sqlite3.connect(path,isolation_level=None,timeout=0)
        b=sqlite3.connect(path,isolation_level=None,timeout=0)
        try:
            check('WAL activation returns observed mode',a.execute('PRAGMA journal_mode=WAL').fetchone()[0]=='wal')
            a.execute('PRAGMA wal_autocheckpoint=0');b.execute('PRAGMA wal_autocheckpoint=0')
            a.execute('CREATE TABLE state(id INTEGER PRIMARY KEY,value INTEGER)');a.execute('INSERT INTO state VALUES (1,10)')
            a.execute('BEGIN');before=a.execute('SELECT value FROM state').fetchone()[0]
            b.execute('UPDATE state SET value=20 WHERE id=1')
            check('writer commits while WAL reader retains earlier snapshot',before==10 and a.execute('SELECT value FROM state').fetchone()[0]==10 and b.execute('SELECT value FROM state').fetchone()[0]==20)
            name=error(a,'UPDATE state SET value=30 WHERE id=1','stale read snapshot cannot be upgraded to writer')
            check('stale upgrade has specific BUSY_SNAPSHOT result',name=='SQLITE_BUSY_SNAPSHOT');a.rollback()
            check('new read observes committed value',a.execute('SELECT value FROM state').fetchone()[0]==20)
            a.execute('BEGIN IMMEDIATE')
            error(b,'BEGIN IMMEDIATE','a second writer is refused while first owns write transaction');a.rollback()
            a.execute('BEGIN');a.execute('SELECT * FROM state').fetchall();b.execute('UPDATE state SET value=21')
            cp=b.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
            check('active reader prevents complete truncate checkpoint',cp[0]==1)
            a.commit();cp=b.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
            check('reader release permits truncate checkpoint',cp[0]==0 and cp[1:]==(0,0))
            check('full outer join preserves unmatched rows',a.execute('WITH x(id) AS (VALUES(1),(2)), y(id) AS (VALUES(2),(3)) SELECT coalesce(x.id,y.id) FROM x FULL OUTER JOIN y USING(id) ORDER BY 1').fetchall()==[(1,),(2,),(3,)])
            check('right join retains right-only row',a.execute('WITH x(id) AS (VALUES(1)), y(id) AS (VALUES(2)) SELECT x.id,y.id FROM x RIGHT JOIN y USING(id)').fetchall()==[(None,2)])
            value=a.execute("SELECT typeof(jsonb('{\"a\":1}')), json_extract(jsonb('{\"a\":1}'),'$.a')").fetchone()
            check('SQLite JSONB is a local BLOB representation',value==('blob',1))
            check('materialization hint syntax and result supported',a.execute('WITH x AS MATERIALIZED (SELECT 3 AS n) SELECT n FROM x').fetchone()[0]==3)
            a.execute('CREATE TABLE typed(id INTEGER PRIMARY KEY,n INTEGER NOT NULL) STRICT')
            try:a.execute("INSERT INTO typed VALUES (1,'not-a-number')")
            except sqlite3.IntegrityError as e:check('STRICT table rejects nonnumeric text for integer',e.sqlite_errorcode==getattr(sqlite3,'SQLITE_CONSTRAINT_DATATYPE',3091))
            else:raise AssertionError('STRICT accepted invalid value')
            a.execute("INSERT INTO typed VALUES (1,'42')")
            check('STRICT still accepts lossless coercion',a.execute('SELECT n,typeof(n) FROM typed').fetchone()==(42,'integer'))
            a.execute('PRAGMA foreign_keys=ON');a.execute('CREATE TABLE parent(id INTEGER PRIMARY KEY,label TEXT)');a.execute('CREATE TABLE child(id INTEGER PRIMARY KEY,parent_id INTEGER REFERENCES parent(id) ON DELETE CASCADE)')
            a.execute("INSERT INTO parent VALUES (1,'old')");a.execute('INSERT INTO child VALUES (1,1)')
            a.execute("INSERT OR REPLACE INTO parent VALUES (1,'replacement')")
            check('REPLACE deletes conflicting parent and cascades child',a.execute('SELECT count(*) FROM child').fetchone()[0]==0)
            a.execute('INSERT INTO child VALUES (2,1)');a.execute("INSERT INTO parent VALUES (1,'updated') ON CONFLICT(id) DO UPDATE SET label=excluded.label")
            check('UPSERT updates parent without REPLACE deletion',a.execute('SELECT count(*) FROM child').fetchone()[0]==1)
            a.create_function('twice',1,lambda x:2*x,deterministic=True)
            check('application-defined SQL function executes',a.execute('SELECT twice(7)').fetchone()[0]==14)
            a.execute('CREATE VIRTUAL TABLE search USING fts5(body)');a.execute("INSERT INTO search VALUES ('database engine')")
            check('fixture build supports FTS5 query',a.execute("SELECT count(*) FROM search WHERE search MATCH 'engine'").fetchone()[0]==1)
            a.execute('PRAGMA synchronous=NORMAL');check('NORMAL setting read back without power-loss claim',a.execute('PRAGMA synchronous').fetchone()[0]==1)
            a.execute('PRAGMA synchronous=FULL');check('FULL setting read back without power-loss claim',a.execute('PRAGMA synchronous').fetchone()[0]==2)
        finally:a.close();b.close()
        c=sqlite3.connect(path,isolation_level=None)
        try:check('WAL mode can be changed back after connections close',c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]=='delete')
        finally:c.close()
    print(json.dumps({'checks':len(passed),'passed':passed,'SQLite':sqlite3.sqlite_version,'scope':'Actual private-file WAL schedules,writer refusal,checkpoint,modern syntax,typing,REPLACE/UPSERT and builtin features. No power-loss/crash durability,network filesystem,extension loading,Android/Room runtime or throughput benchmark.'},indent=2))

if __name__=='__main__':main()
