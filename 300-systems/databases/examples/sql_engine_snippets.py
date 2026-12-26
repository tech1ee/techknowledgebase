"""Execute every SQL fence in the engine chapter against its named fixture."""
from pathlib import Path
import json
import re
import sqlite3
import tempfile
from owned_postgres import OwnedPostgres


def main():
    chapter=Path(__file__).resolve().parents[1]/'sql-databases-complete.md'
    blocks=re.findall(r'```sql\n(.*?)```',chapter.read_text(),re.S)
    assert len(blocks)==7,'Review newly added or removed SQL fences'
    with OwnedPostgres() as lab:
        lab.init('source',"shared_buffers='16MB'\nmax_connections=20")
        lab.start('source')
        for i,block in enumerate(blocks[:6],1):
            output=lab.sql(block)
            if i==2:assert 't|f|null' in output
            if i==3:assert '{}' in output and '"x": 9' in output
            print('PASS PostgreSQL fence',i)
        assert lab.sql("SELECT attributes #>> '{specs,storage}' FROM products WHERE id=1")=='512'
        assert lab.sql("SELECT count(*) FROM products WHERE attributes->>'brand'='Alpha'")=='1'
    with tempfile.TemporaryDirectory(prefix='sqlite-pragmas-') as folder:
        db=sqlite3.connect(Path(folder)/'fixture.db',isolation_level=None)
        try:
            db.executescript(blocks[6])
            assert db.execute('PRAGMA journal_mode').fetchone()[0]=='wal'
            assert db.execute('PRAGMA synchronous').fetchone()[0]==2
            assert db.execute('PRAGMA foreign_keys').fetchone()[0]==1
            assert db.execute('PRAGMA busy_timeout').fetchone()[0]==5000
        finally:db.close()
    print('PASS SQLite fence7 configuration readback')
    print(json.dumps({'SQL_fences_executed':7,'PostgreSQL_fences':6,'SQLite_fences':1,'scope':'Actual syntax and selected-result/configuration checks against private fixtures; not performance or power-loss validation.'},indent=2))

if __name__=='__main__':main()
