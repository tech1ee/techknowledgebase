"""Actual SQLite FTS5 external-content index,transactions and snapshot checks."""
from contextlib import closing
from pathlib import Path
import json,sqlite3,tempfile

def quote_phrase(text):return '"'+text.replace('"','""')+'"'

def main():
    passed=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        passed.append(name)
    with tempfile.TemporaryDirectory(prefix='tech-search-') as directory:
        path=Path(directory)/'fixture.db'
        with closing(sqlite3.connect(path)) as db,closing(sqlite3.connect(path)) as reader:
            db.execute('PRAGMA journal_mode=WAL')
            db.executescript('''
            CREATE TABLE docs(id INTEGER PRIMARY KEY,tenant TEXT NOT NULL,sku TEXT UNIQUE,title TEXT,body TEXT,price_cents INTEGER);
            CREATE VIRTUAL TABLE fts USING fts5(title,body,content='docs',content_rowid='id',tokenize='porter unicode61');
            CREATE TRIGGER ai AFTER INSERT ON docs BEGIN INSERT INTO fts(rowid,title,body) VALUES(new.id,new.title,new.body); END;
            CREATE TRIGGER ad AFTER DELETE ON docs BEGIN INSERT INTO fts(fts,rowid,title,body) VALUES('delete',old.id,old.title,old.body); END;
            CREATE TRIGGER au AFTER UPDATE ON docs BEGIN
              INSERT INTO fts(fts,rowid,title,body) VALUES('delete',old.id,old.title,old.body);
              INSERT INTO fts(rowid,title,body) VALUES(new.id,new.title,new.body); END;
            ''')
            db.executemany('INSERT INTO docs VALUES(?,?,?,?,?,?)',[
                (1,'a','A-001','Running shoes','Lightweight shoes for running on roads.',10000),
                (2,'a','A-002','Trail boots','Boots for rocky trails.',12000),
                (3,'b','B-001','needle','Running running running performance.',9000),
                (4,'a','A-003','Portable storage','Backup device with exact error E-104.',15000),
                (5,'a','A-004','Road shoes','Comfortable running shoes needle.',11000)])
            db.commit()
            def search(query,tenant='a',con=db):return con.execute('SELECT d.id,bm25(fts,3.0,1.0) FROM fts JOIN docs d ON d.id=fts.rowid WHERE fts MATCH ? AND d.tenant=? ORDER BY bm25(fts,3.0,1.0),d.id',(query,tenant)).fetchall()
            check('porter tokenizer matches running for run',set(x[0] for x in search('run'))=={1,5})
            check('substring SQL and token stemming are different operations',db.execute("SELECT count(*) FROM docs WHERE title LIKE '% run %'").fetchone()[0]==0 and bool(search('run')))
            check('phrase uses indexed word positions',set(x[0] for x in search('"running shoes"'))=={1,5})
            check('AND and OR have different candidate sets',not search('running AND trails') and set(x[0] for x in search('running OR trails'))=={1,2,5})
            check('structured SKU lookup preserves exact identifier',db.execute('SELECT id FROM docs WHERE sku=?',('A-003',)).fetchone()==(4,))
            check('bound SQL value is not a SQL predicate',db.execute('SELECT count(*) FROM docs WHERE sku=?',("x' OR 1=1 --",)).fetchone()==(0,))
            check('quoted FTS user phrase does not become OR syntax',not search(quote_phrase('running OR trails')))
            global_first=db.execute("SELECT d.tenant FROM fts JOIN docs d ON d.id=fts.rowid WHERE fts MATCH 'needle' ORDER BY bm25(fts,3.0,1.0),d.id LIMIT 1").fetchone()[0]
            check('global top-one can be foreign while eligible result exists',global_first=='b' and search('needle')[0][0]==5)
            check('facet over eligible running candidates has correct population',db.execute("SELECT count(*) FROM fts JOIN docs d ON d.id=fts.rowid WHERE fts MATCH 'run' AND d.tenant='a'").fetchone()[0]==2)
            check('SQLite BM25 orders smaller scores first',all(row[1]<=0 for row in search('run')))
            db.execute("UPDATE docs SET body='ephemeral only' WHERE id=2");check('writer sees transactional FTS update',bool(search('ephemeral')));db.rollback()
            check('rollback restores source and postings together',not search('ephemeral') and bool(search('trails')))
            reader.execute('BEGIN');before=search('run',con=reader)
            db.execute("UPDATE docs SET title='Winter footwear',body='snow only' WHERE id=5");db.commit()
            check('WAL reader retains old snapshot across writer commit',search('run',con=reader)==before and not search('snow',con=reader))
            reader.rollback();check('new read sees newly committed index and source',not any(x[0]==5 for x in search('run',con=reader)) and search('snow',con=reader)[0][0]==5)
            db.execute('DELETE FROM docs WHERE id=2');db.commit();check('delete trigger removes old terms',not search('trails'))
            row=db.execute('SELECT id,title,body FROM docs WHERE id=5').fetchone()
            db.execute("INSERT INTO fts(fts,rowid,title,body) VALUES('delete',?,?,?)",row);db.commit()
            check('external-content row count does not prove postings integrity',db.execute('SELECT count(*) FROM fts').fetchone()[0]==db.execute('SELECT count(*) FROM docs').fetchone()[0] and not search('snow'))
            db.execute("INSERT INTO fts(fts) VALUES('rebuild')");db.commit();check('rebuild restores derived postings from source',search('snow')[0][0]==5)
            db.execute("INSERT INTO docs VALUES(6,'a','A-005','Snippet','needle <img src=x> example',1)");db.commit()
            snippet=db.execute("SELECT snippet(fts,1,'<mark>','</mark>','...',12) FROM fts WHERE fts MATCH 'needle' AND rowid=6").fetchone()[0]
            check('snippet marks matches but is not HTML sanitization','<img' in snippet and '<mark>needle</mark>' in snippet)
        with closing(sqlite3.connect(path)) as reopened:check('FTS postings survive owned store reopen',reopened.execute("SELECT rowid FROM fts WHERE fts MATCH 'snow'").fetchall()==[(5,)])
    print(json.dumps({'checks':len(passed),'passed':passed,'sqlite':sqlite3.sqlite_version,'scope':'Actual FTS5 porter/unicode61 external-content triggers,WAL snapshots,ranking,query syntax,tenant SQL predicate,rebuild and snippet bytes. Private files removed. Not Elasticsearch/Lucene ranking parity,distributed refresh/PIT,authorization service,language benchmark or browser rendering.'},indent=2))
if __name__=='__main__':main()
