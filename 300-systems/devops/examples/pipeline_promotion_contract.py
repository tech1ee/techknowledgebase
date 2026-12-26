"""One build, two private filesystem promotions and actual zipapp execution."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import platform
import subprocess
import sys
from pipeline_artifact_lab import Evidence, build, digest, gate


def run():
    passed=[]
    artifact=build('source-a','release')  # Exactly one build in this runner.
    evidence=Evidence('source-a','fixture-builder','fixture-run',digest(artifact),frozenset({'contract'}))
    policy=dict(source='source-a',builder='fixture-builder',run='fixture-run',required=frozenset({'contract'}))
    accepted=gate(artifact,evidence,**policy);passed.append('gate accepts exact fixture artifact and trusted fixture declaration')
    with TemporaryDirectory(prefix='pipeline-contract-') as temporary:
        for environment in ['staging','production']:
            path=Path(temporary)/environment/'app.pyz';path.parent.mkdir()
            path.write_bytes(accepted)
            assert digest(path.read_bytes())==evidence.digest
            passed.append(environment+' copy retains exact digest')
            output=subprocess.check_output([sys.executable,str(path)],text=True)
            assert json.loads(output)=={'source':'source-a','message':'release'}
            passed.append(environment+' zipapp executes expected content')
        path.write_bytes(path.read_bytes()+b'changed')
        try:gate(path.read_bytes(),evidence,**policy)
        except ValueError:passed.append('altered promoted file is refused by original evidence')
        else:raise AssertionError('alteration accepted')
    return {'checks':len(passed),'passed':passed,'python':platform.python_version(),
            'scope':'One locally built zipapp copied to two owned temporary directories and executed in fresh Python processes. Evidence identity/test labels are trusted fixture declarations, not authenticated attestations or actual CI test claims. No service deployment, environment approval, cloud identity, crash-atomic install, rollback or health checks.'}


if __name__=='__main__':print(json.dumps(run(),indent=2))
