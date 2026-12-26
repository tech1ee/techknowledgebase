"""Actual OpenTofu local backend/builtin provider checks; no cloud provider."""
from pathlib import Path
import argparse
import json
import os
import shutil
import shlex
import subprocess
import sys
import tempfile
import time


def run(binary):
    binary=str(Path(binary).resolve());passed=[]
    env={k:v for k,v in os.environ.items() if not k.startswith(('TF_','TOFU_','AWS_','AZURE_','GOOGLE_','ARM_'))}
    env.update(TF_CLI_CONFIG_FILE=os.devnull,TF_IN_AUTOMATION='1',CHECKPOINT_DISABLE='1')
    with tempfile.TemporaryDirectory(prefix='tech-iac-contract-') as directory:
        root=Path(directory);work=root/'state';shutil.copytree(Path(__file__).parent/'iac-lab',work)
        def cli(*args,ok=True,cwd=work):
            p=subprocess.run([binary,*args],cwd=cwd,env=env,capture_output=True,text=True,timeout=90)
            if ok and p.returncode:raise AssertionError((args,p.stdout[-3000:],p.stderr[-3000:]))
            return p
        def check(name,condition):
            if not condition:raise AssertionError(name)
            passed.append(name)
        def state():return json.loads(cli('show','-json').stdout)
        def resources():return state().get('values',{}).get('root_module',{}).get('resources',[])
        init=cli('init','-input=false','-no-color')
        check('init uses builtin provider without registry package', 'built in' in init.stdout.lower() or 'built-in' in init.stdout.lower())
        check('configuration validates',json.loads(cli('validate','-json').stdout)['valid'])
        cli('fmt','-check')
        p=cli('plan','-input=false','-no-color','-detailed-exitcode','-out=initial.plan',ok=False)
        check('initial plan reports pending changes with exit two',p.returncode==2)
        plan=json.loads(cli('show','-json','initial.plan').stdout)
        check('initial plan records one create action',plan['resource_changes'][0]['change']['actions']==['create'])
        cli('apply','-input=false','-no-color','initial.plan')
        original=resources()[0]['values']['id'];check('apply records builtin resource identity',bool(original))
        check('unchanged normal plan reports no changes',cli('plan','-input=false','-no-color','-detailed-exitcode',ok=False).returncode==0)
        check('sensitive output is redacted in ordinary display','public-fixture-do-not-use' not in cli('output','-no-color').stdout and '<sensitive>' in cli('output','-no-color').stdout)
        check('unencrypted local state retains sensitive fixture bytes','public-fixture-do-not-use' in (work/'terraform.tfstate').read_text())
        check('machine-readable state exposes sensitive output value',state()['values']['outputs']['redacted']['value']=='public-fixture-do-not-use')
        cli('plan','-input=false','-no-color','-var=revision=v2','-out=candidate.plan')
        config=work/'main.tf';config.write_text(config.read_text().replace('default = "v1"','default = "v3"'))
        cli('apply','-input=false','-no-color','candidate.plan')
        check('saved plan applies its reviewed values despite later config edit',resources()[0]['values']['input']['revision']=='v2')
        cli('plan','-input=false','-no-color','-var=revision=v4','-out=stale.plan')
        cli('apply','-input=false','-auto-approve','-no-color','-var=revision=v5')
        stale=cli('apply','-input=false','-no-color','stale.plan',ok=False)
        check('saved plan is refused after intervening state update',stale.returncode!=0 and 'Saved plan is stale' in (stale.stdout+stale.stderr))
        default_id=resources()[0]['values']['id']
        cli('workspace','new','other');cli('apply','-input=false','-auto-approve','-no-color','-var=revision=other')
        check('CLI workspace has independent resource state',resources()[0]['values']['id']!=default_id and (work/'terraform.tfstate.d'/'other'/'terraform.tfstate').exists())
        cli('workspace','select','default')
        check('return to original workspace preserves its state',resources()[0]['values']['id']==default_id)
        config.write_text(config.read_text().replace('"terraform_data" "release"','"terraform_data" "service"').replace('terraform_data.release.','terraform_data.service.')+'\nmoved {\n  from = terraform_data.release\n  to = terraform_data.service\n}\n')
        cli('plan','-input=false','-no-color','-var=revision=v5','-out=moved.plan')
        moved=json.loads(cli('show','-json','moved.plan').stdout)['resource_changes'][0]
        check('moved address does not require replacement',moved['previous_address']=='terraform_data.release' and moved['change']['actions']==['no-op'])
        cli('apply','-input=false','-no-color','moved.plan')
        check('address migration preserves resource identity',resources()[0]['address']=='terraform_data.service' and resources()[0]['values']['id']==default_id)
        cli('destroy','-input=false','-auto-approve','-no-color','-var=revision=v5')
        check('destroy removes builtin record from selected state',resources()==[])
        # Hold an actual local backend lock while a fixture-only provisioner waits.
        locked=root/'locked';locked.mkdir();ready=root/'ready';release=root/'release'
        helper=root/'wait.py';helper.write_text('from pathlib import Path\nimport sys,time\nPath(sys.argv[1]).touch()\nend=time.monotonic()+30\nwhile not Path(sys.argv[2]).exists():\n if time.monotonic()>end: raise SystemExit(2)\n time.sleep(.05)\n')
        command=' '.join(shlex.quote(x) for x in [sys.executable,str(helper),str(ready),str(release)])
        (locked/'main.tf').write_text('resource "terraform_data" "held" {\n provisioner "local-exec" {\n command = '+json.dumps(command)+'\n }\n}\n')
        cli('init','-input=false','-no-color',cwd=locked)
        first=subprocess.Popen([binary,'apply','-input=false','-auto-approve','-no-color'],cwd=locked,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            end=time.monotonic()+15
            while not ready.exists():
                if first.poll() is not None:raise AssertionError(first.communicate())
                if time.monotonic()>end:raise AssertionError('fixture never held lock')
                time.sleep(.05)
            second=cli('plan','-input=false','-no-color','-lock-timeout=0s',ok=False,cwd=locked)
            check('local backend refuses concurrent operation while lock held',second.returncode!=0 and 'state lock' in (second.stdout+second.stderr).lower())
        finally:
            release.touch();stdout,stderr=first.communicate(timeout=20)
            if first.returncode:raise AssertionError((stdout,stderr))
        check('owned lock holder finishes after release',first.returncode==0)
        cli('destroy','-input=false','-auto-approve','-no-color',cwd=locked)
        cli('workspace','select','other');cli('destroy','-input=false','-auto-approve','-no-color','-var=revision=other')
        version=json.loads(cli('version','-json').stdout)
        return {'checks':len(passed),'passed':passed,'version':version,'scope':'Actual OpenTofu local backend and builtin terraform_data only. Public fake sensitive value; owned temporary state/workspaces/plans; one owned local-exec wait fixture for locking. No cloud credentials/provider,remote backend,real infrastructure drift,import,encryption,cloud rollback or production provisioning.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--tofu',required=True);a=parser.parse_args();print(json.dumps(run(a.tofu),indent=2))
