"""Schema/query/migration correctness checks on an owned private PostgreSQL cluster.

Optional: --node-pg /absolute/path/to/node_modules/pg runs the pool contract too.
No application connection string or default PG* environment is used.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--node-pg', type=Path)
    args = parser.parse_args()
    bins = {n: shutil.which(n) for n in ['initdb', 'pg_ctl', 'psql']}
    if not all(bins.values()): raise SystemExit('PostgreSQL binaries required on PATH')
    root = Path(tempfile.mkdtemp(prefix='tech-design-', dir='/tmp'))
    data, sock = root / 'data', root / 'sock'; sock.mkdir(mode=0o700)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    checks = []

    def run(argv, **kw):
        return subprocess.run(argv, text=True, capture_output=True, env=env, timeout=40, **kw)

    def sql(s, error=False):
        r = run([bins['psql'], '-XqAt', '-h', str(sock), '-p', '5432', '-d', 'postgres',
                 '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose'], input=s)
        if error:
            assert r.returncode != 0, r.stdout
            return r.stderr
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def check(label, condition):
        assert condition, label
        checks.append(label); print('PASS', label, flush=True)

    def array(query):
        return json.loads(sql('SELECT coalesce(json_agg(t),\'[]\'::json) FROM (' + query + ') t;'))

    try:
        r = run([bins['initdb'], '-D', str(data), '-A', 'trust', '--no-locale']); assert r.returncode == 0, r.stderr
        r = run([bins['pg_ctl'], '-D', str(data), '-w', 'start', '-l', str(root / 'postgres.log'),
                 '-o', f"-k {sock} -h '' -p 5432 -c shared_preload_libraries=pg_stat_statements"]); assert r.returncode == 0, r.stderr
        version = sql('SHOW server_version;')
        sql('CREATE EXTENSION pg_stat_statements;')
        sql('''CREATE TABLE tenant(id integer PRIMARY KEY);
          CREATE TABLE author(tenant_id integer REFERENCES tenant(id), id integer,
             name text NOT NULL, email text NOT NULL, PRIMARY KEY(tenant_id,id));
          CREATE UNIQUE INDEX author_email ON author(tenant_id, lower(email));
          CREATE TABLE post(tenant_id integer NOT NULL, id integer NOT NULL,
             author_id integer NOT NULL, created_at timestamptz NOT NULL, title text NOT NULL,
             status text NOT NULL CHECK(status IN ('draft','published','deleted')),
             PRIMARY KEY(tenant_id,id), FOREIGN KEY(tenant_id,author_id) REFERENCES author(tenant_id,id));
          INSERT INTO tenant VALUES(1),(2);
          INSERT INTO author VALUES(1,10,'Ada','Ada@example.test'),(1,11,'Lin','Lin@example.test'),(2,20,'Other','Other@example.test');
          INSERT INTO post SELECT 1,i,CASE WHEN i%2=0 THEN 10 ELSE 11 END,
             '2026-01-01'::timestamptz + (i/3)*interval '1 second','Post '||i,
             CASE WHEN i=1 THEN 'deleted' ELSE 'published' END FROM generate_series(1,8) g(i);
          CREATE INDEX post_feed ON post(tenant_id,created_at DESC,id DESC) WHERE status='published';''')
        check('composite foreign key rejects a cross-tenant author',
              '23503' in sql("INSERT INTO post VALUES(1,99,20,now(),'wrong tenant','published');", error=True))
        check('expression uniqueness rejects case-normalized duplicate within tenant',
              '23505' in sql("INSERT INTO author VALUES(1,12,'Duplicate','ADA@example.test');", error=True))
        check('domain check rejects an unknown status',
              '23514' in sql("UPDATE post SET status='hidden' WHERE tenant_id=1 AND id=1;", error=True))
        order = "SELECT id,created_at FROM post WHERE tenant_id=1 AND status='published'"
        all_rows = array(order + ' ORDER BY created_at DESC,id DESC')
        pages = []; cursor = None
        while True:
            pred = '' if cursor is None else f" AND (created_at,id) < ('{cursor['created_at']}'::timestamptz,{cursor['id']})"
            page = array(order + pred + ' ORDER BY created_at DESC,id DESC LIMIT 2')
            if not page: break
            pages += page; cursor = page[-1]
        check('composite keyset visits timestamp ties exactly once', pages == all_rows)
        first = all_rows[:2]; cursor = first[-1]
        wrong = array(order + f" AND created_at < '{cursor['created_at']}'::timestamptz ORDER BY created_at DESC,id DESC")
        check('timestamp-only cursor loses a tied row', len(first + wrong) < len(all_rows))
        sql("INSERT INTO post VALUES(1,9,10,'2027-01-01','newest','published');")
        offset = array(order + ' ORDER BY created_at DESC,id DESC OFFSET 2 LIMIT 2')
        correct = array(order + f" AND (created_at,id) < ('{cursor['created_at']}'::timestamptz,{cursor['id']}) ORDER BY created_at DESC,id DESC LIMIT 2")
        check('new insertion shifts OFFSET but does not move the keyset boundary',
              offset[0]['id'] == first[-1]['id'] and correct == all_rows[2:4])

        sql('CREATE TABLE choice(id integer PRIMARY KEY,a boolean,b boolean); INSERT INTO choice VALUES(1,true,true),(2,true,false),(3,false,true);')
        union_all = sql('SELECT count(*) FROM (SELECT id FROM choice WHERE a UNION ALL SELECT id FROM choice WHERE b) q;')
        original = sql('SELECT count(*) FROM choice WHERE a OR b;')
        check('UNION ALL rewrite can duplicate rows matched by both predicates', original == '3' and union_all == '4')
        sql('CREATE TABLE parent(id integer PRIMARY KEY); CREATE TABLE child(parent_id integer, amount integer); INSERT INTO parent VALUES(1),(2); INSERT INTO child VALUES(1,10),(1,20),(2,30);')
        full = sql('SELECT count(*) FROM parent p JOIN child c ON c.parent_id=p.id;')
        limited = sql('SELECT count(*) FROM parent p JOIN LATERAL (SELECT * FROM child c WHERE c.parent_id=p.id ORDER BY amount LIMIT 1) c ON true;')
        check('LATERAL LIMIT changes join results rather than merely hinting a plan', full == '3' and limited == '2')

        sql('''CREATE TABLE profile(id integer PRIMARY KEY, old_name text,
             new_name text, name_migrated boolean NOT NULL DEFAULT false);
             INSERT INTO profile(id,old_name) VALUES(1,'Ada'),(2,NULL),(3,'Lin'),(4,'Old');''')
        sql("UPDATE profile SET old_name='New',new_name='New',name_migrated=true WHERE id=4;")
        batch = '''WITH batch AS (SELECT id FROM profile WHERE NOT name_migrated ORDER BY id LIMIT 2 FOR UPDATE)
                   UPDATE profile p SET new_name=p.old_name,name_migrated=true FROM batch b WHERE p.id=b.id RETURNING p.id;'''
        calls = 0
        while sql(batch):
            calls += 1
            assert calls <= 3, 'migration did not make progress'
        check('explicit migration marker completes even when source is NULL',
              sql('SELECT count(*) FROM profile WHERE NOT name_migrated;') == '0' and calls == 2 and sql('SELECT new_name IS NULL FROM profile WHERE id=2;') == 't')
        check('backfill preserves an already migrated dual-write value', sql('SELECT new_name FROM profile WHERE id=4;') == 'New')
        check('backfill is restartable and idempotent after completion', sql(batch) == '')

        sql('CREATE MATERIALIZED VIEW author_counts AS SELECT author_id,count(*) AS n FROM post GROUP BY author_id;')
        before = sql('SELECT n FROM author_counts WHERE author_id=10;')
        sql("INSERT INTO post VALUES(1,10,10,'2027-01-02','later','published');")
        stale = sql('SELECT n FROM author_counts WHERE author_id=10;')
        sql('REFRESH MATERIALIZED VIEW author_counts;')
        check('materialized view stays stale until explicit refresh', before == stale and int(sql('SELECT n FROM author_counts WHERE author_id=10;')) == int(before)+1)
        diagnostic = array('SELECT query,calls,total_exec_time,mean_exec_time,max_exec_time,rows,shared_blks_hit,shared_blks_read,temp_blks_read,temp_blks_written FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 20')
        check('current pg_stat_statements diagnostic runs with execution-time columns', bool(diagnostic) and all(r['calls'] > 0 for r in diagnostic))
        print(json.dumps({'PostgreSQL': version, 'checks':len(checks), 'passed':checks},indent=2))
        if args.node_pg:
            node = shutil.which('node')
            if not node: raise RuntimeError('Node required for optional pool check')
            r = run([node, str(Path(__file__).with_name('postgres_pool_contract.cjs')),
                     str(args.node_pg.resolve()), str(sock), os.environ.get('USER', '')])
            print(r.stdout); assert r.returncode == 0, r.stderr
    finally:
        if data.exists() and run([bins['pg_ctl'], '-D', str(data), 'status']).returncode == 0:
            r = run([bins['pg_ctl'], '-D', str(data), '-m', 'fast', '-w', 'stop'])
            if r.returncode != 0: raise RuntimeError(f'Owned server stop failed; retained {root}')
        shutil.rmtree(root)


if __name__ == '__main__': main()
