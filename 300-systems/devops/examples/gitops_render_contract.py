"""Offline Git/Kustomize identity experiment; never contacts a Kubernetes API."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import yaml


def run():
    passed=[]
    with tempfile.TemporaryDirectory(prefix='tech-gitops-render-') as temporary:
        work=Path(temporary);repo=work/'repo';shutil.copytree(Path(__file__).parent/'gitops-lab',repo)
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_AUTHOR_NAME='Local lesson',GIT_AUTHOR_EMAIL='lesson@example.invalid',GIT_COMMITTER_NAME='Local lesson',GIT_COMMITTER_EMAIL='lesson@example.invalid',GIT_TERMINAL_PROMPT='0',KUBECONFIG=str(work/'unused-kubeconfig'))
        def cmd(*args,ok=True):
            p=subprocess.run(args,cwd=repo,env=env,text=True,capture_output=True,timeout=30)
            if ok and p.returncode:raise AssertionError((args,p.stderr))
            return p
        def git(*args):return cmd('git',*args).stdout.strip()
        def render():return list(yaml.safe_load_all(cmd('kubectl','kustomize','overlays/production').stdout))
        def get(objects,kind):return next(o for o in objects if o['kind']==kind)
        def check(name,condition):
            if not condition:raise AssertionError(name)
            passed.append(name)
        git('init','--initial-branch=main');git('add','.');git('commit','-m','Declare baseline')
        first=git('rev-parse','HEAD');one=render();d=get(one,'Deployment');c=get(one,'ConfigMap')
        check('unchanged local inputs render equal objects',render()==one)
        check('overlay applies namespace to both namespaced objects',all(o['metadata']['namespace']=='lesson-production' for o in one))
        check('overlay changes desired replicas to three',d['spec']['replicas']==3)
        image=d['spec']['template']['spec']['containers'][0]['image']
        check('renderer preserves declared digest reference','@sha256:' in image)
        ref=d['spec']['template']['spec']['containers'][0]['envFrom'][0]['configMapRef']['name']
        check('generator rewrites Pod reference to hashed ConfigMap',ref==c['metadata']['name'] and ref!='lesson-settings')
        config=repo/'base/kustomization.yaml';source=config.read_text();config.write_text(source.replace('message=one','message=two'))
        two=render();new=get(two,'ConfigMap');newd=get(two,'Deployment')
        check('uncommitted inputs change render without changing commit',git('rev-parse','HEAD')==first and two!=one)
        check('configuration content change produces a new generated name',new['metadata']['name']!=c['metadata']['name'] and new['data']['message']=='two')
        check('changed generated name changes Pod template reference',newd['spec']['template']!=d['spec']['template'])
        check('configuration change leaves image digest unchanged',newd['spec']['template']['spec']['containers'][0]['image']==image)
        git('add','.');git('commit','-m','Change desired message');second=git('rev-parse','HEAD')
        check('new commit identifies changed desired source',second!=first and render()==two)
        git('revert','--no-edit',second);third=git('rev-parse','HEAD')
        check('revert is a new commit with prior rendered objects',third not in {first,second} and render()==one)
        deploy=repo/'base/deployment.yaml';deployment_source=deploy.read_text();deploy.write_text(deployment_source.replace(image,'example.invalid/lesson:latest'))
        unpinned=get(render(),'Deployment')['spec']['template']['spec']['containers'][0]['image']
        check('rendering does not enforce digest pinning',unpinned.endswith(':latest'))
        deploy.write_text(deployment_source)
        config.write_text('apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n  - absent.yaml\n')
        refusal=cmd('kubectl','kustomize','overlays/production',ok=False)
        check('missing declared resource refuses rendering',refusal.returncode!=0 and 'absent.yaml' in refusal.stderr)
        config.write_text(source);check('restored private fixture renders original desired state',render()==one)
        versions=json.loads(cmd('kubectl','version','--client','-o','json').stdout)
        return {'checks':len(passed),'passed':passed,'git':git('--version'),'kubectl_client':versions,'pyyaml':yaml.__version__,'scope':'Actual offline Git commits/revert and kubectl embedded Kustomize rendering in an owned temporary repository. No Kubernetes API,Argo CD,Flux,registry,image execution,live drift,pruning,health or production rollback. example.invalid image is deliberately a non-runnable render fixture.','cleanup':'Temporary repository removed by context manager;global/system Git configuration excluded;no remote configured.'}


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
