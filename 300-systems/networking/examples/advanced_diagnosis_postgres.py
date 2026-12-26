"""Exercise diagnosis against a newly created private PostgreSQL cluster only."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys

DATABASE_EXAMPLES = Path(__file__).resolve().parents[2] / 'databases/examples'
sys.path.insert(0, str(DATABASE_EXAMPLES))
from owned_postgres import OwnedPostgres


def run(node_pg):
    module = Path(node_pg).resolve()
    if not (module / 'package.json').is_file():
        raise ValueError('pass an installed node-postgres module explicitly')
    with OwnedPostgres() as server:
        server.init('source')
        server.start('source')
        result = server.run(['node', str(Path(__file__).with_name('advanced_pool_contract.cjs')),
                             str(module), str(server.socket('source')),
                             os.environ.get('USER', ''),
                             str(Path(__file__).with_name('advanced-diagnosis-queries.sql'))])
        if result.returncode:
            raise RuntimeError(result.stderr)
        record = json.loads(result.stdout)
        record['postgres'] = server.sql('SHOW server_version')
        record['cleanup'] = 'Node clients/pool ended;owned PostgreSQL stopped and private directory removed by context manager;no existing cluster accepted.'
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--node-pg', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.node_pg), indent=2))
