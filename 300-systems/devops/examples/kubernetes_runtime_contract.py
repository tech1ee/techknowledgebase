"""Workload/API checks on a caller-owned disposable kind cluster only."""
from pathlib import Path
import argparse
import base64
import copy
import json
import os
import subprocess
import time
import uuid
from urllib.parse import urlparse
import yaml


def run(kubeconfig, context, image):
    if not context.startswith('kind-tech-kube-'):
        raise ValueError('use a separately owned kind-tech-kube-* context')
    prefix=['kubectl','--kubeconfig',str(Path(kubeconfig).resolve()),'--context',context]
    env=dict(os.environ);env.pop('KUBECONFIG',None)
    def raw(*args, payload=None, ok=True):
        p=subprocess.run(prefix+list(args),env=env,input=payload,text=True,capture_output=True,timeout=120)
        if ok and p.returncode:raise AssertionError((args,p.stdout[-2000:],p.stderr[-3000:]))
        return p
    cfg=json.loads(raw('config','view','--minify','-o','json').stdout)
    if urlparse(cfg['clusters'][0]['cluster']['server']).hostname not in {'127.0.0.1','localhost','::1'}:
        raise ValueError('expected owned loopback API endpoint')
    namespace='lesson-'+uuid.uuid4().hex[:10];clientns=namespace+'-client';passed=[];owns_crd=False
    def k(*args,**kwargs):return raw('-n',namespace,*args,**kwargs)
    def get(kind,name=None):return json.loads(k('get',kind,*([name] if name else []),'-o','json').stdout)
    def apply(obj,server=False,ok=True):return k('apply',*(['--server-side','--field-manager=lesson-reconciler'] if server else []),'-f','-',payload=json.dumps(obj),ok=ok)
    def check(name,condition):
        if not condition:raise AssertionError(name)
        passed.append(name);print('PASS '+name,flush=True,file=__import__('sys').stderr)
    def wait(fn,timeout=90):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if fn():return
            time.sleep(.4)
        raise AssertionError('condition timed out')
    def pods():return [p for p in get('pods')['items'] if p['metadata'].get('labels',{}).get('app')=='lesson' and not p['metadata'].get('deletionTimestamp')]
    def ready(p):return any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))
    def stable():return len(pods())==2 and all(ready(p) for p in pods())
    def endpoints():return [e for s in get('endpointslices')['items'] if s['metadata']['labels'].get('kubernetes.io/service-name')=='lesson' for e in s['endpoints']]
    def request(pod,path,post=False):
        script="import urllib.request; print(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8000"+path+"',method='"+('POST' if post else 'GET')+"'),timeout=2).read().decode())"
        return json.loads(k('exec',pod,'--','python','-c',script).stdout)
    fixture=Path(__file__).parent/'kubernetes-lab'
    docs=list(yaml.safe_load_all((fixture/'workload.yaml').read_text()))
    deploy=next(x for x in docs if x['kind']=='Deployment');deploy['spec']['template']['spec']['containers'][0]['image']=image
    template=deploy['spec']['template']
    try:
        raw('create','namespace',namespace)
        raw('label','namespace',namespace,'pod-security.kubernetes.io/enforce=restricted','pod-security.kubernetes.io/enforce-version=v1.37')
        for obj in docs:
            p=k('apply','--dry-run=server','--validate=strict','-f','-',payload=json.dumps(obj));assert p.returncode==0
            apply(obj)
        check('workload manifests pass strict server validation',True)
        bad=copy.deepcopy(deploy);bad['spec']['unknownExampleField']=True
        refusal=k('apply','--dry-run=server','--validate=strict','-f','-',payload=json.dumps(bad),ok=False)
        check('unknown Deployment spec field is refused',refusal.returncode!=0 and 'unknown field' in refusal.stderr)
        k('rollout','status','deployment/lesson','--timeout=90s');wait(stable)
        check('two ready replicas reconcile to requested count',stable())
        first=pods()[0];first_name=first['metadata']['name'];uid=first['metadata']['uid']
        owner=first['metadata']['ownerReferences'][0];rs=get('replicaset',owner['name'])
        check('Pod owner is ReplicaSet owned by Deployment',owner['kind']=='ReplicaSet' and rs['metadata']['ownerReferences'][0]['kind']=='Deployment')
        check('Service selects two ready EndpointSlice targets',sum(e['conditions'].get('ready') is True for e in endpoints())==2)
        check('application runs as declared nonroot identity',request(first_name,'/identity')['uid']==65532)
        restarts=first['status']['containerStatuses'][0]['restartCount']
        request(first_name,'/control/not-ready',True)
        wait(lambda:sum(e['conditions'].get('ready') is True for e in endpoints())==1)
        time.sleep(3)
        check('readiness failure does not restart container',get('pod',first_name)['status']['containerStatuses'][0]['restartCount']==restarts)
        other=next(p['metadata']['name'] for p in pods() if p['metadata']['name']!=first_name)
        result=json.loads(k('exec',other,'--','python','-c',"import urllib.request; print(urllib.request.urlopen('http://lesson/identity',timeout=2).read().decode())").stdout)
        check('Service HTTP request reaches remaining ready target',result['pod']==other)
        request(first_name,'/control/ready',True);wait(stable)
        k('exec',first_name,'--','python','-c',"from pathlib import Path; Path('/scratch/marker').write_text('retained')")
        request(first_name,'/control/not-live',True)
        wait(lambda:get('pod',first_name)['status']['containerStatuses'][0]['restartCount']>restarts and ready(get('pod',first_name)))
        check('liveness restarts container under same Pod UID',get('pod',first_name)['metadata']['uid']==uid)
        check('probe restart invokes handled SIGTERM and exit zero',get('pod',first_name)['status']['containerStatuses'][0]['lastState']['terminated']['exitCode']==0 and 'handled SIGTERM' in k('logs',first_name,'--previous').stdout)
        check('emptyDir survives container restart',k('exec',first_name,'--','cat','/scratch/marker').stdout=='retained')
        before={p['metadata']['uid'] for p in pods()}
        k('patch','configmap','lesson-config','--type=merge','-p',json.dumps({'data':{'message':'v2'}}))
        wait(lambda:request(first_name,'/identity')['file']=='v2',timeout=150)
        identity=request(first_name,'/identity')
        check('projected ConfigMap updates while environment remains old',identity['file']=='v2' and identity['env']=='v1')
        check('ConfigMap update alone leaves Pod UIDs unchanged',{p['metadata']['uid'] for p in pods()}==before)
        k('delete','pod',first_name,'--wait=true');wait(stable)
        new=next(p for p in pods() if p['metadata']['uid'] not in before)
        check('replacement Pod receives a different UID',new['metadata']['uid']!=uid)
        check('replacement emptyDir does not retain deleted Pod data',k('exec',new['metadata']['name'],'--','test','!','-e','/scratch/marker').returncode==0)
        check('new Pod reads current ConfigMap environment',request(new['metadata']['name'],'/identity')['env']=='v2')
        oversized={'apiVersion':'v1','kind':'Pod','metadata':{'name':'oversized'},'spec':copy.deepcopy(template['spec'])}
        oversized['spec']['containers'][0]['resources']['requests']['cpu']='1000';oversized['spec']['containers'][0]['resources']['limits']['cpu']='1000'
        apply(oversized)
        wait(lambda:any(c['type']=='PodScheduled' and c['status']=='False' and c.get('reason')=='Unschedulable' for c in get('pod','oversized')['status'].get('conditions',[])))
        check('unfulfillable CPU request remains unscheduled',get('pod','oversized')['status']['phase']=='Pending')
        k('delete','pod','oversized','--wait=false')
        k('set','image','deployment/lesson','app=lesson-app:missing')
        wait(lambda:any(c['type']=='Progressing' and c.get('reason')=='ProgressDeadlineExceeded' for c in get('deployment','lesson')['status'].get('conditions',[])),timeout=65)
        check('failed rollout does not automatically restore template image',get('deployment','lesson')['spec']['template']['spec']['containers'][0]['image']=='lesson-app:missing')
        check('old ready replicas remain in this controlled failed rollout',sum(e['conditions'].get('ready') is True for e in endpoints())==2)
        k('rollout','undo','deployment/lesson');k('rollout','status','deployment/lesson','--timeout=90s');wait(stable)
        check('explicit undo restores working image revision',get('deployment','lesson')['spec']['template']['spec']['containers'][0]['image']==image)
        # API authorization and admission checks.
        policy=yaml.safe_load((fixture/'ingress-policy.yaml').read_text())
        check('NetworkPolicy illustration passes API dry run only',k('create','--dry-run=server','-f','-',payload=json.dumps(policy)).returncode==0)
        sa={'apiVersion':'v1','kind':'ServiceAccount','metadata':{'name':'reader'}};apply(sa)
        apply({'apiVersion':'rbac.authorization.k8s.io/v1','kind':'Role','metadata':{'name':'read-config'},'rules':[{'apiGroups':[''],'resources':['configmaps'],'verbs':['get']}]})
        apply({'apiVersion':'rbac.authorization.k8s.io/v1','kind':'RoleBinding','metadata':{'name':'read-config'},'subjects':[{'kind':'ServiceAccount','name':'reader','namespace':namespace}],'roleRef':{'apiGroup':'rbac.authorization.k8s.io','kind':'Role','name':'read-config'}})
        subject='system:serviceaccount:'+namespace+':reader'
        check('scoped reader can get ConfigMaps',k('auth','can-i','get','configmaps','--as='+subject).stdout.strip()=='yes')
        check('scoped reader cannot get Secrets',k('auth','can-i','get','secrets','--as='+subject,ok=False).stdout.strip()=='no')
        apply({'apiVersion':'v1','kind':'Secret','metadata':{'name':'fake-secret'},'stringData':{'token':'public-fixture-only'}})
        check('API Secret data is reversible base64 representation',base64.b64decode(get('secret','fake-secret')['data']['token']).decode()=='public-fixture-only')
        writable={'apiVersion':'v1','kind':'Pod','metadata':{'name':'writable-root'},'spec':copy.deepcopy(template['spec'])}
        writable['spec']['containers'][0]['securityContext']['readOnlyRootFilesystem']=False
        check('restricted policy does not require readOnlyRootFilesystem',k('create','--dry-run=server','-f','-',payload=json.dumps(writable)).returncode==0)
        privileged=copy.deepcopy(writable);privileged['metadata']['name']='privileged';privileged['spec']['containers'][0]['securityContext'].update(privileged=True,allowPrivilegeEscalation=True)
        p=k('create','--dry-run=server','-f','-',payload=json.dumps(privileged),ok=False)
        check('restricted admission refuses privileged container',p.returncode!=0 and 'violates PodSecurity' in p.stderr)
        # PDB constrains voluntary eviction, not a direct Pod delete.
        apply({'apiVersion':'policy/v1','kind':'PodDisruptionBudget','metadata':{'name':'lesson'},'spec':{'minAvailable':2,'selector':{'matchLabels':{'app':'lesson'}}}})
        wait(lambda:get('pdb','lesson').get('status',{}).get('currentHealthy')==2 and get('pdb','lesson')['status']['disruptionsAllowed']==0)
        victim=pods()[0]['metadata']['name']
        eviction={'apiVersion':'policy/v1','kind':'Eviction','metadata':{'name':victim,'namespace':namespace}}
        p=raw('create','--raw','/api/v1/namespaces/'+namespace+'/pods/'+victim+'/eviction','-f','-',payload=json.dumps(eviction),ok=False)
        check('PDB refuses voluntary eviction below minimum',p.returncode!=0 and 'disruption budget' in p.stderr.lower())
        old={p['metadata']['uid'] for p in pods()};k('delete','pod',victim,'--wait=true');wait(stable)
        check('direct Pod deletion bypasses PDB protection',{p['metadata']['uid'] for p in pods()}!=old)
        # Namespace scope alone is not a traffic boundary on this default kind network.
        raw('create','namespace',clientns)
        client={'apiVersion':'v1','kind':'Pod','metadata':{'name':'cross-client','namespace':clientns},'spec':{'restartPolicy':'Never','automountServiceAccountToken':False,'containers':[{'name':'client','image':image,'imagePullPolicy':'Never','command':['python','-c',"import urllib.request; print(urllib.request.urlopen('http://lesson."+namespace+".svc.cluster.local/identity',timeout=5).read().decode())"]}]}}
        raw('apply','-f','-',payload=json.dumps(client))
        wait(lambda:json.loads(raw('-n',clientns,'get','pod','cross-client','-o','json').stdout)['status']['phase'] in {'Succeeded','Failed'})
        check('separate namespace alone does not block Service traffic',json.loads(raw('-n',clientns,'get','pod','cross-client','-o','json').stdout)['status']['phase']=='Succeeded')
        # Owned CRD and one-shot reconciliation; never impersonate a real operator API.
        if raw('get','crd','lessonconfigs.learning.example',ok=False).returncode==0:raise ValueError('CRD already exists; refuse takeover')
        crd=yaml.safe_load((fixture/'crd.yaml').read_text());raw('create','-f','-',payload=json.dumps(crd));owns_crd=True
        raw('wait','--for=condition=Established','crd/lessonconfigs.learning.example','--timeout=30s')
        cr={'apiVersion':'learning.example/v1','kind':'LessonConfig','metadata':{'name':'render'},'spec':{'message':'one'}};apply(cr)
        check('CRD creation alone does not create application child',k('get','configmap','rendered-render',ok=False).returncode!=0)
        invalid=copy.deepcopy(cr);invalid['metadata']['name']='invalid';invalid['spec']['replicas']=0
        p=k('create','-f','-',payload=json.dumps(invalid),ok=False)
        check('custom schema rejects invalid replica count',p.returncode!=0 and 'greater than or equal to 1' in p.stderr)
        def reconcile():
            observed=get('lessonconfig','render');child='rendered-render'
            current=k('get','configmap',child,'-o','json',ok=False)
            if current.returncode==0 and not any(o.get('uid')==observed['metadata']['uid'] and o.get('controller') for o in json.loads(current.stdout)['metadata'].get('ownerReferences',[])):
                raise ValueError('refuse foreign child ownership')
            desired={'apiVersion':'v1','kind':'ConfigMap','metadata':{'name':child,'ownerReferences':[{'apiVersion':'learning.example/v1','kind':'LessonConfig','name':'render','uid':observed['metadata']['uid'],'controller':True}]},'data':{'message':observed['spec']['message']}}
            apply(desired,server=True)
            k('patch','lessonconfig','render','--subresource=status','--type=merge','-p',json.dumps({'status':{'observedGeneration':observed['metadata']['generation'],'renderedMessage':observed['spec']['message']}}))
        apply({'apiVersion':'v1','kind':'ConfigMap','metadata':{'name':'rendered-render'},'data':{'message':'foreign'}})
        try:reconcile()
        except ValueError:check('reconciler refuses an unowned existing child',True)
        else:raise AssertionError('foreign child adopted')
        k('delete','configmap','rendered-render');reconcile();child=get('configmap','rendered-render');reconcile()
        check('repeated reconciliation preserves child identity and desired data',get('configmap','rendered-render')['metadata']['uid']==child['metadata']['uid'] and child['data']['message']=='one')
        othermanager={'apiVersion':'v1','kind':'ConfigMap','metadata':{'name':'rendered-render'},'data':{'message':'other'}}
        p=k('apply','--server-side','--field-manager=other-manager','-f','-',payload=json.dumps(othermanager),ok=False)
        check('server-side apply reports conflicting field ownership',p.returncode!=0 and 'conflict' in p.stderr.lower())
        k('patch','lessonconfig','render','--type=merge','-p',json.dumps({'spec':{'message':'two'}}));reconcile();observed=get('lessonconfig','render')
        check('explicit reconciliation updates child and observed generation',get('configmap','rendered-render')['data']['message']=='two' and observed['status']['observedGeneration']==observed['metadata']['generation'])
        k('delete','lessonconfig','render');wait(lambda:k('get','configmap','rendered-render',ok=False).returncode!=0)
        check('owner reference enables child garbage collection',True)
        return {'checks':len(passed),'passed':passed,'kubernetes':json.loads(raw('version','-o','json').stdout),'pyyaml':yaml.__version__,'scope':'Owned one-node kind cluster/private kubeconfig/namespace and owned CRD. Actual API/controller/service/probe/config/RBAC/PSA/PDB/schema/SSA/GC behavior. Impersonated authorization reviews and manual one-shot reconciliation,not an installed operator. No HA/node failure,cloud load balancer,NetworkPolicy enforcement,real secrets,encryption-at-rest,metrics/HPA,external secret provider or production availability certification.'}
    finally:
        raw('delete','namespace',clientns,namespace,'--ignore-not-found','--wait=false',ok=False)
        if owns_crd:raw('delete','crd','lessonconfigs.learning.example','--wait=false',ok=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--kubeconfig',required=True);p.add_argument('--context',required=True);p.add_argument('--image',required=True);a=p.parse_args();print(json.dumps(run(a.kubeconfig,a.context,a.image),indent=2))
