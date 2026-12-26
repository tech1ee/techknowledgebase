"""Run six PostgreSQL prepared-transaction checks in an owned private cluster.

Requires initdb, pg_ctl and psql on PATH. No default or supplied database is used.
No TCP listener; the trust-authenticated Unix socket lives in a private directory.
"""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile


def main():
    binaries = {name: shutil.which(name) for name in ('initdb', 'pg_ctl', 'psql')}
    if not all(binaries.values()):
        raise SystemExit('Install PostgreSQL server/client tools and add them to PATH.')
    root = Path(tempfile.mkdtemp(prefix='tech-prepared-'))
    data, sockets = root / 'data', root / 'sockets'
    sockets.mkdir(mode=0o700)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    running = False

    def run(args, **kwargs):
        return subprocess.run(args, env=env, text=True, capture_output=True, timeout=40, **kwargs)

    def ctl(action):
        args = [binaries['pg_ctl'], '-D', str(data), '-w', action]
        if action == 'start':
            args += ['-l', str(root / 'postgres.log'), '-o',
                     f"-k {sockets} -h '' -p 5432 -c max_prepared_transactions=10"]
        else:
            args += ['-m', 'fast']
        return run(args)

    def sql(statement, *, expect_error=False):
        result = run([binaries['psql'], '-X', '-q', '-A', '-t', '-h', str(sockets),
                      '-p', '5432', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1',
                      '-v', 'VERBOSITY=verbose'], input=statement)
        if expect_error:
            assert result.returncode != 0, result.stdout
        else:
            assert result.returncode == 0, result.stderr
        return result

    try:
        initialized = run([binaries['initdb'], '-D', str(data), '-A', 'trust', '--no-locale'])
        assert initialized.returncode == 0, initialized.stderr
        started = ctl('start'); assert started.returncode == 0, started.stderr
        running = True
        version = sql('SHOW server_version;').stdout.strip()
        sql('CREATE TABLE account(id integer PRIMARY KEY, balance integer NOT NULL); INSERT INTO account VALUES(1, 100);')
        sql("BEGIN; UPDATE account SET balance=75 WHERE id=1; PREPARE TRANSACTION 'lesson-commit';")
        assert sql("SELECT count(*) FROM pg_prepared_xacts WHERE gid='lesson-commit';").stdout.strip() == '1'
        print('PASS prepared state outlives its originating connection')
        assert sql('SELECT balance FROM account WHERE id=1;').stdout.strip() == '100'
        print('PASS ordinary MVCC read sees prior committed value')
        blocked = sql('BEGIN; SELECT * FROM account WHERE id=1 FOR UPDATE NOWAIT;', expect_error=True)
        assert '55P03' in blocked.stderr, blocked.stderr
        print('PASS conflicting row lock rejected with SQLSTATE 55P03')
        stopped = ctl('stop'); assert stopped.returncode == 0, stopped.stderr
        running = False
        started = ctl('start'); assert started.returncode == 0, started.stderr
        running = True
        assert sql("SELECT count(*) FROM pg_prepared_xacts WHERE gid='lesson-commit';").stdout.strip() == '1'
        print('PASS prepared state survives an owned server restart')
        sql("COMMIT PREPARED 'lesson-commit';")
        assert sql('SELECT balance FROM account WHERE id=1;').stdout.strip() == '75'
        print('PASS different session can commit the prepared transaction')
        sql("BEGIN; UPDATE account SET balance=10 WHERE id=1; PREPARE TRANSACTION 'lesson-abort';")
        sql("ROLLBACK PREPARED 'lesson-abort';")
        assert sql('SELECT balance FROM account WHERE id=1;').stdout.strip() == '75'
        assert sql('SELECT count(*) FROM pg_prepared_xacts;').stdout.strip() == '0'
        print('PASS rollback preserves prior balance and leaves no prepared transactions')
        print('PostgreSQL', version, ': six checks passed; private cluster only')
    finally:
        if data.exists() and run([binaries['pg_ctl'], '-D', str(data), 'status']).returncode == 0:
            stopped = ctl('stop')
            if stopped.returncode != 0:
                # Do not delete a live server's files.
                raise RuntimeError(f'Owned PostgreSQL stop failed; files retained at {root}')
        shutil.rmtree(root)


if __name__ == '__main__':
    main()
