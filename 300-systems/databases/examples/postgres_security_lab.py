"""Run real RLS and lock-monitoring checks inside an owned PostgreSQL cluster.
Requires --node-pg /absolute/path/to/node_modules/pg and Node on PATH.
"""
from pathlib import Path
import argparse
import os
import shutil
from owned_postgres import OwnedPostgres


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--node-pg', type=Path, required=True)
    args = parser.parse_args(); node = shutil.which('node')
    if not node: raise SystemExit('Node is required')
    with OwnedPostgres() as pg:
        pg.init('source'); pg.start('source', '-c shared_preload_libraries=pg_stat_statements')
        pg.sql('''CREATE EXTENSION pg_stat_statements;
          CREATE ROLE lesson_owner NOLOGIN NOSUPERUSER NOBYPASSRLS;
          CREATE ROLE lesson_app LOGIN NOSUPERUSER NOBYPASSRLS;
          CREATE ROLE lesson_denied LOGIN NOSUPERUSER NOBYPASSRLS;
          CREATE SCHEMA lesson AUTHORIZATION lesson_owner;
          CREATE TABLE lesson.document(id integer PRIMARY KEY,tenant_id integer NOT NULL,title text NOT NULL);
          ALTER TABLE lesson.document OWNER TO lesson_owner;
          INSERT INTO lesson.document VALUES(1,1,'one'),(2,2,'other'),(3,1,'three');
          GRANT USAGE ON SCHEMA lesson TO lesson_app,lesson_denied;
          GRANT SELECT,INSERT,UPDATE,DELETE ON lesson.document TO lesson_app;
          ALTER TABLE lesson.document ENABLE ROW LEVEL SECURITY;
          CREATE TABLE public.lock_fixture(id integer PRIMARY KEY,value integer);
          INSERT INTO public.lock_fixture VALUES(1,0);''')
        r = pg.run([node,str(Path(__file__).with_name('postgres_security_contract.cjs')),
                    str(args.node_pg.resolve()),str(pg.socket('source')),os.environ.get('USER','')])
        print(r.stdout); assert r.returncode == 0, r.stderr


if __name__ == '__main__': main()
