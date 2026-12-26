"""Run already-compiled native fixtures in private directories and fresh processes."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    p=argparse.ArgumentParser();p.add_argument('--swiftdata',required=True);p.add_argument('--coredata',required=True);args=p.parse_args()
    results=[]
    with tempfile.TemporaryDirectory(prefix='mobile-apple-lab-') as folder:
        root=Path(folder)
        for label,cmd in [
            ('seed',[args.swiftdata,'seed',str(root/'migrate.store')]),
            ('migrate',[args.swiftdata,'migrate',str(root/'migrate.store')]),
            ('verify',[args.swiftdata,'verify',str(root/'migrate.store')]),
            ('contexts',[args.swiftdata,'contexts',str(root/'contexts.store')]),
            ('CoreData',[args.coredata,str(root/'coredata.sqlite')])]:
            run=subprocess.run(cmd,text=True,capture_output=True,timeout=30)
            if run.returncode!=0:raise RuntimeError(label+' failed\n'+run.stdout+'\n'+run.stderr)
            data=json.loads(run.stdout[run.stdout.index('{'):]);results.append({'fixture':label,**data})
            for check in data['passed']:print('PASS',label,check)
    print(json.dumps({'checks':sum(x['checks'] for x in results),'results':results,'scope':'Actual native macOS frameworks,SwiftData seed/migrate/reopen in separate processes,Core Data private store. Caller compiles with local SDK. All stores owned and removed; no phone,CloudKit,UI,network or power-loss validation.'},indent=2))

if __name__=='__main__':main()
