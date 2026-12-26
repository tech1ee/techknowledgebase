"""Logical restore, native incremental combination, and named-target PITR on owned PG17+."""
from pathlib import Path
import json
import shlex
import shutil
import sys
from owned_postgres import OwnedPostgres


def literal(s): return "'" + str(s).replace("'", "''") + "'"


def main():
    tools = ['pg_dump', 'pg_dumpall', 'pg_restore', 'pg_basebackup', 'pg_verifybackup', 'pg_combinebackup']
    passed = []
    def check(label, condition):
        assert condition, label
        passed.append(label); print('PASS', label, flush=True)
    with OwnedPostgres(tools) as pg:
        archive = pg.root / 'archive'; archive.mkdir(mode=0o700)
        command = f"{shlex.quote(sys.executable)} {shlex.quote(str(Path(__file__).with_name('archive_file.py').resolve()))} '%p' '{archive}/%f'"
        pg.init('source', "wal_level=replica\narchive_mode=on\nsummarize_wal=on\narchive_command=" + literal(command))
        pg.start('source'); version = pg.sql('SHOW server_version;')
        pg.sql("CREATE TABLE document(id integer PRIMARY KEY,title text NOT NULL CHECK(length(title)>0)); INSERT INTO document VALUES(1,'baseline'); CREATE ROLE lesson_reader NOLOGIN;")
        dump = pg.root / 'logical.dump'
        r = pg.run([pg.bins['pg_dump'], *pg.connection(), '-d', 'postgres', '-Fc', '-f', str(dump)]); assert r.returncode == 0, r.stderr
        globals_dump = pg.run([pg.bins['pg_dumpall'], *pg.connection(), '--globals-only']); assert globals_dump.returncode == 0, globals_dump.stderr
        check('cluster roles are captured separately from the database dump', 'CREATE ROLE lesson_reader;' in globals_dump.stdout)
        pg.sql('CREATE DATABASE logical_restore;')
        r = pg.run([pg.bins['pg_restore'], *pg.connection(), '-d', 'logical_restore', '--exit-on-error', '--single-transaction', str(dump)]); assert r.returncode == 0, r.stderr
        check('logical custom-format dump restores known contents', pg.sql('SELECT title FROM document WHERE id=1;', database='logical_restore') == 'baseline')
        check('logical restore retains enforced constraints', '23514' in pg.sql("INSERT INTO document VALUES(2,'');", database='logical_restore', error=True))
        base = pg.root / 'base'
        def backup(dest, previous=None):
            argv = [pg.bins['pg_basebackup'], *pg.connection(), '-D', str(dest), '-X', 'stream', '--checkpoint=fast']
            if previous: argv += ['--incremental', str(previous / 'backup_manifest')]
            r = pg.run(argv); assert r.returncode == 0, r.stderr
        backup(base)
        r = pg.run([pg.bins['pg_verifybackup'], str(base)])
        check('physical backup manifest and required WAL verify', r.returncode == 0)
        corrupt = pg.root / 'corrupt'; shutil.copytree(base, corrupt)
        with (corrupt / 'PG_VERSION').open('a') as f: f.write('corruption')
        r = pg.run([pg.bins['pg_verifybackup'], str(corrupt)])
        check('verification rejects a modified backup file', r.returncode != 0 and 'PG_VERSION' in r.stderr)
        pg.sql("INSERT INTO document VALUES(2,'after base');")
        incr = pg.root / 'incremental'; backup(incr, base)
        check('native incremental backup contains incremental relation files', any(p.name.startswith('INCREMENTAL.') for p in incr.rglob('*')))
        combined = pg.root / 'combined'
        r = pg.run([pg.bins['pg_combinebackup'], '-o', str(combined), str(base), str(incr)]); assert r.returncode == 0, r.stderr
        r = pg.run([pg.bins['pg_verifybackup'], str(combined)])
        check('combined full backup verifies after ordered chain reconstruction', r.returncode == 0)
        shutil.copytree(combined, pg.data('combined_restore'))
        pg.start('combined_restore', '-c archive_mode=off')
        check('combined backup actually starts and includes later data', pg.sql('SELECT count(*) FROM document;', 'combined_restore') == '2')
        pg.stop('combined_restore')
        # A named target is after the base backup's consistent end and before the mistake.
        pg.sql("INSERT INTO document VALUES(3,'must survive');")
        pg.sql("SELECT pg_create_restore_point('before_mistake');")
        pg.sql('DELETE FROM document;')
        check('source really contains the later destructive transaction', pg.sql('SELECT count(*) FROM document;') == '0')
        pg.sql('SELECT pg_switch_wal();')
        # Wait for every completed segment queued by the switch, not just any older receipt.
        pg.until(lambda: not list((pg.data('source') / 'pg_wal/archive_status').glob('*.ready')), 'archive backlog drained')
        pg.stop('source')
        restore_command = f"cp '{archive}/%f' '%p'"
        def prepare(name, target):
            shutil.copytree(base, pg.data(name))
            (pg.data(name) / 'recovery.signal').touch()
            with (pg.data(name) / 'postgresql.auto.conf').open('a') as f:
                f.write('\nrestore_command=' + literal(restore_command) + '\nrecovery_target_name=' + literal(target)
                        + "\nrecovery_target_action='pause'\n")
        prepare('pitr', 'before_mistake')
        pg.start('pitr', '-c archive_mode=off')
        pg.until(lambda: pg.sql('SELECT pg_get_wal_replay_pause_state();', 'pitr') == 'paused', 'recovery at named target')
        check('PITR reaches and pauses at the named target', pg.sql('SELECT pg_is_in_recovery();', 'pitr') == 't')
        check('PITR includes post-backup data but excludes the later deletion', pg.sql('SELECT string_agg(id::text,\',\' ORDER BY id) FROM document;', 'pitr') == '1,2,3')
        check('paused recovery remains read-only for inspection', '25006' in pg.sql("INSERT INTO document VALUES(4,'too soon');", 'pitr', error=True))
        pg.sql('SELECT pg_wal_replay_resume();', 'pitr')
        pg.until(lambda: pg.sql('SELECT pg_is_in_recovery();', 'pitr') == 'f', 'end targeted recovery')
        pg.sql("INSERT INTO document VALUES(4,'new timeline');", 'pitr')
        check('resuming a reached target ends recovery and permits a new history', pg.sql('SELECT count(*) FROM document;', 'pitr') == '4')
        pg.stop('pitr')
        prepare('missing_target', 'never_created')
        pg.start('missing_target', '-c archive_mode=off', allow_failure=True)
        pg.until(lambda: pg.run([pg.bins['pg_ctl'], '-D', str(pg.data('missing_target')), 'status']).returncode != 0, 'unreachable target shuts down recovery')
        log = (pg.root / 'missing_target.log').read_text()
        check('unreachable named target fails instead of silently certifying success', 'recovery ended before configured recovery target was reached' in log)
        print(json.dumps({'PostgreSQL':version, 'checks':len(passed), 'passed':passed},indent=2))


if __name__ == '__main__': main()
