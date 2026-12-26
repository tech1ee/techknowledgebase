"""Owned PostgreSQL storage/physical-replication experiment, standard library only.

Requires initdb, pg_ctl, psql, pg_basebackup on PATH. Uses private Unix sockets;
ignores PG* environment variables. Never connects to an existing database.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import time


def main():
    binaries = {n: shutil.which(n) for n in ['initdb', 'pg_ctl', 'psql', 'pg_basebackup']}
    if not all(binaries.values()):
        raise SystemExit('PostgreSQL server and client binaries must be on PATH')
    # Short root: macOS Unix-domain socket paths have a small length limit.
    root = Path(tempfile.mkdtemp(prefix='tech-sr-', dir='/tmp'))
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    data = {n: root / n for n in ['primary', 'standby']}
    sock = {n: root / (n + '-sock') for n in data}
    for p in sock.values(): p.mkdir(mode=0o700)
    pending = None
    passed = []

    def run(args, **kwargs):
        return subprocess.run(args, env=env, text=True, capture_output=True, timeout=40, **kwargs)

    def ctl(name, action):
        args = [binaries['pg_ctl'], '-D', str(data[name]), '-w', action]
        if action == 'start':
            args += ['-l', str(root / (name + '.log')), '-o',
                     f"-k {sock[name]} -h '' -p 5432 -c wal_level=replica -c max_wal_senders=4"]
        else: args += ['-m', 'fast']
        r = run(args); assert r.returncode == 0, r.stderr + r.stdout

    def sql_args(name):
        return [binaries['psql'], '-X', '-q', '-A', '-t', '-h', str(sock[name]),
                '-p', '5432', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose']

    def sql(statement, name='primary', error=False):
        r = run(sql_args(name), input=statement)
        if error:
            assert r.returncode != 0, r.stdout
            return r.stderr
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def check(label, condition):
        assert condition, label
        passed.append(label); print('PASS', label, flush=True)

    def until(predicate, description):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if predicate(): return
            time.sleep(.05)
        raise AssertionError('Timed out: ' + description)

    def plan(statement, settings=''):
        return json.loads(sql(settings + 'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + statement))[0]['Plan']

    def nodes(p):
        yield p
        for child in p.get('Plans', []): yield from nodes(child)

    def only_scan(p):
        return next(n for n in nodes(p) if n['Node Type'] == 'Index Only Scan')

    try:
        r = run([binaries['initdb'], '-D', str(data['primary']), '-A', 'trust', '--no-locale'])
        assert r.returncode == 0, r.stderr
        ctl('primary', 'start')
        version = sql('SHOW server_version;')
        sql('''CREATE TABLE orders(id integer PRIMARY KEY, customer_id integer NOT NULL,
                 total_cents integer NOT NULL, padding text NOT NULL)
                 WITH (autovacuum_enabled=false);
               INSERT INTO orders SELECT i, i % 1000, i % 10000, repeat('x', 120)
                 FROM generate_series(1,100000) AS g(i);
               CREATE INDEX orders_customer_cover ON orders(customer_id, id) INCLUDE(total_cents);
               VACUUM (ANALYZE) orders;''')
        q = 'SELECT id,total_cents FROM orders WHERE customer_id=42 ORDER BY id LIMIT 10;'
        p = plan(q)
        check('selective ordered query uses covering index without Sort',
              only_scan(p)['Index Name'] == 'orders_customer_cover' and all(n['Node Type'] != 'Sort' for n in nodes(p)))
        check('all-visible pages allow zero heap fetches after VACUUM', only_scan(p)['Heap Fetches'] == 0)
        # Changing an INCLUDE payload also changes the index entry, so this is not HOT.
        sql('UPDATE orders SET total_cents=total_cents+1 WHERE id=42;')
        p = plan(q)
        check('covering index still fetches heap after page visibility is cleared', only_scan(p)['Heap Fetches'] > 0)
        sql('VACUUM (ANALYZE) orders;')
        check('VACUUM restores heap-free execution for this fixture', only_scan(plan(q))['Heap Fetches'] == 0)
        p = plan('SELECT sum(length(padding)) FROM orders;', 'SET max_parallel_workers_per_gather=0;')
        check('whole-table aggregation chooses sequential scan', any(n['Node Type'] == 'Seq Scan' for n in nodes(p)))
        check('index and sequential access produce the same query result',
              sql(q) == sql('SET enable_indexscan=off; SET enable_indexonlyscan=off; SET enable_bitmapscan=off;' + q))

        sql('CREATE TABLE marker(id integer PRIMARY KEY, value text NOT NULL); INSERT INTO marker VALUES(1,\'initial\');')
        r = run([binaries['pg_basebackup'], '-h', str(sock['primary']), '-p', '5432',
                 '-D', str(data['standby']), '-X', 'stream', '-R', '--checkpoint=fast'])
        assert r.returncode == 0, r.stderr
        # This file belongs to the disposable standby. No credentials required on its private socket.
        with (data['standby'] / 'postgresql.auto.conf').open('a') as f:
            f.write(f"\nprimary_conninfo = 'host={sock['primary']} port=5432 application_name=lesson_standby'\n")
        ctl('standby', 'start')
        until(lambda: sql("SELECT count(*) FROM pg_stat_replication WHERE application_name='lesson_standby' AND state='streaming';") == '1', 'streaming connection')
        diagnostic = json.loads(sql('SELECT json_agg(t) FROM (SELECT application_name,state,sync_state,sent_lsn,write_lsn,flush_lsn,replay_lsn,pg_wal_lsn_diff(pg_current_wal_lsn(),replay_lsn) AS bytes_ahead_of_replay,write_lag,flush_lag,replay_lag FROM pg_stat_replication) t;'))
        assert len(diagnostic) == 1 and diagnostic[0]['application_name'] == 'lesson_standby'
        check('physical standby is in recovery and has base-backup data', sql('SELECT pg_is_in_recovery();', 'standby') == 't' and sql('SELECT value FROM marker;', 'standby') == 'initial')
        check('standby rejects ordinary table writes', '25006' in sql("UPDATE marker SET value='illegal';", 'standby', error=True))

        sql('SELECT pg_wal_replay_pause();', 'standby')
        until(lambda: sql('SELECT pg_get_wal_replay_pause_state();', 'standby') == 'paused', 'replay paused')
        sql("SET synchronous_commit=on; UPDATE marker SET value='async';")
        token = sql('SELECT pg_current_wal_lsn();')
        check('local durable commit with no synchronous set can leave stale replica', sql('SELECT value FROM marker;', 'standby') == 'initial')
        sql('SELECT pg_wal_replay_resume();', 'standby')
        until(lambda: sql(f"SELECT pg_last_wal_replay_lsn() >= '{token}'::pg_lsn;", 'standby') == 't', 'replay token')
        check('same-timeline replay token permits a fresh statement to see the write', sql('SELECT value FROM marker;', 'standby') == 'async')

        sql("ALTER SYSTEM SET synchronous_standby_names='FIRST 1 (lesson_standby)';")
        sql('SELECT pg_reload_conf();')
        until(lambda: sql("SELECT count(*) FROM pg_stat_replication WHERE application_name='lesson_standby' AND sync_state='sync';") == '1', 'synchronous standby')
        sql('SELECT pg_wal_replay_pause();', 'standby')
        until(lambda: sql('SELECT pg_get_wal_replay_pause_state();', 'standby') == 'paused', 'second replay pause')
        sql("SET synchronous_commit=on; UPDATE marker SET value='flushed';")
        check('synchronous remote flush does not imply replay visibility', sql('SELECT value FROM marker;', 'standby') == 'async')
        pending = subprocess.Popen(sql_args('primary'), env=env, text=True, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        pending.stdin.write("SET application_name='lesson_apply'; SET synchronous_commit=remote_apply; UPDATE marker SET value='applied';\n")
        pending.stdin.close(); pending.stdin = None
        until(lambda: sql("SELECT count(*) FROM pg_stat_activity WHERE application_name='lesson_apply' AND wait_event='SyncRep';") == '1', 'remote_apply commit waiting')
        check('remote_apply waits while standby replay is paused', pending.poll() is None)
        sql('SELECT pg_wal_replay_resume();', 'standby')
        stdout, stderr = pending.communicate(timeout=15)
        assert pending.returncode == 0, stderr
        pending = None
        check('remote_apply acknowledgement precedes a fresh visible replica read', sql('SELECT value FROM marker;', 'standby') == 'applied')

        # A manual safe ordering demonstration, not an HA controller or partition simulation.
        ctl('primary', 'stop')
        check('promotion occurs only after owned former primary is stopped', sql('SELECT pg_promote(true, 10);', 'standby') == 't')
        assert sql('SELECT value FROM marker;', 'standby') == 'applied'
        sql("UPDATE marker SET value='promoted';", 'standby')
        check('promoted instance accepts writes and retains completed data', sql('SELECT value FROM marker;', 'standby') == 'promoted')
        print(json.dumps({'PostgreSQL': version, 'checks': len(passed), 'passed': passed}, indent=2))
    finally:
        # Resume first so an outstanding synchronous commit can finish before shutdown.
        if pending is not None:
            try: sql('SELECT pg_wal_replay_resume();', 'standby')
            except Exception: pass
            try: pending.communicate(timeout=5)
            except subprocess.TimeoutExpired: pending.kill(); pending.communicate()
        failures = []
        for name in ['standby', 'primary']:
            if data[name].exists() and run([binaries['pg_ctl'], '-D', str(data[name]), 'status']).returncode == 0:
                try: ctl(name, 'stop')
                except Exception as e: failures.append(str(e))
        if failures: raise RuntimeError(f'Owned server stop failed; retained {root}: {failures}')
        shutil.rmtree(root)


if __name__ == '__main__': main()
