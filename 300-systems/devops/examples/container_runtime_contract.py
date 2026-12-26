"""Owned Docker-engine experiment. Requires an explicit disposable context.

No context switch, prune, global resource cleanup or real secrets. The caller
creates/destroys any VM. Only this run's containers, volumes and tags are removed.
"""
import argparse
from datetime import datetime
import tarfile
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request
import uuid


def run(context, base):
    token = 'tech-ct-' + uuid.uuid4().hex[:10]
    fixture = Path(__file__).parent/'container-lab'
    passed = []
    resources = []
    images = []
    env = dict(os.environ)
    for key in ['DOCKER_HOST', 'DOCKER_CONTEXT', 'COMPOSE_FILE', 'COMPOSE_PROJECT_NAME', 'BUILDKIT_HOST', 'BUILDX_BUILDER']:
        env.pop(key, None)
    env['DOCKER_BUILDKIT']='1'
    env['BUILDX_BUILDER']=context
    docker = ['docker', '--context', context]

    def call(*args, ok=True):
        result = subprocess.run(docker+list(args), env=env, text=True, capture_output=True, timeout=300)
        if ok and result.returncode:
            raise AssertionError((args, result.stdout[-3000:], result.stderr[-3000:]))
        return result

    def inspect(name): return json.loads(call('inspect', name).stdout)[0]
    def check(name, condition):
        if not condition: raise AssertionError(name)
        passed.append(name)
    def wait(predicate, seconds=40):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            if predicate(): return
            time.sleep(.2)
        raise AssertionError('condition deadline exceeded')
    def request(name, path, method='GET'):
        # Inside-container request; no assumptions about VM host forwarding.
        code="import urllib.request; print(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8000"+path+"',method='"+method+"'),timeout=2).read().decode())"
        return json.loads(call('exec',name,'python','-c',code).stdout)

    with tempfile.TemporaryDirectory(prefix=token) as directory:
        root=Path(directory);ctx=root/'context';shutil.copytree(fixture,ctx)
        (ctx/'fixture.txt').write_text('included public fixture')
        (ctx/'.env').write_text('not a real credential')
        secret=root/'build-key';marker='FAKE_BUILD_SECRET_'+uuid.uuid4().hex;secret.write_text(marker)
        runtime=token+':runtime';checked=token+':checked';leaky=token+':leaky';alias=token+':alias'
        images += [runtime,checked,leaky,alias]
        env['CONTAINER_LAB_IMAGE']=runtime
        compose=['compose','-p',token,'-f',str(ctx/'compose.yaml')]
        try:
            call('build','--no-cache','--progress=plain','--build-arg','BASE='+base,'--secret','id=fixture_key,src='+str(secret),'-t',runtime,str(ctx))
            image=inspect(runtime)
            rebuilt=call('build','--progress=plain','--build-arg','BASE='+base,'--secret','id=fixture_key,src='+str(secret),'-t',runtime,str(ctx))
            check('unchanged rebuild reuses cache and image ID', 'CACHED' in rebuilt.stderr and inspect(runtime)['Id']==image['Id'])
            call('build','--progress=plain','--target','checked','--build-arg','BASE='+base,'--secret','id=fixture_key,src='+str(secret),'-t',checked,str(ctx))
            check('COPY context includes ordinary fixture',call('run','--rm',checked,'test','-f','/src/fixture.txt').returncode==0)
            check('dockerignore excludes env from copied context',call('run','--rm',checked,'test','!','-e','/src/.env').returncode==0)
            check('build secret mount absent after build step',call('run','--rm',checked,'test','!','-e','/run/secrets/fixture_key').returncode==0)
            for tag in [checked,runtime]:
                archive=root/(tag.split(':')[-1]+'.tar');call('image','save','-o',str(archive),tag)
                check(tag.split(':')[-1]+' saved image excludes fake build-secret bytes',marker.encode() not in archive.read_bytes())
                if tag==runtime:
                    with tarfile.open(archive) as saved:
                        manifest=json.load(saved.extractfile('manifest.json'))
                        cfg=json.load(saved.extractfile(manifest[0]['Config']))
                    check('metadata instructions need not add filesystem layers',any(h.get('empty_layer') for h in cfg['history']) and len(cfg['history'])>len(cfg['rootfs']['diff_ids']))
            leak=root/'leak';leak.mkdir();(leak/'fake-secret').write_text(marker)
            (leak/'Dockerfile').write_text('ARG BASE\nFROM ${BASE}\nCOPY fake-secret /fake-secret\nRUN rm /fake-secret\n')
            call('build','--build-arg','BASE='+base,'-t',leaky,str(leak))
            check('deleted copied file absent in merged filesystem',call('run','--rm',leaky,'test','!','-e','/fake-secret').returncode==0)
            archive=root/'leaky.tar';call('image','save','-o',str(archive),leaky)
            check('deleted copied secret survives in saved image layer',marker.encode() in archive.read_bytes())
            call('tag',runtime,alias);old=inspect(alias)['Id'];call('tag',leaky,alias)
            check('tag can move to different content',inspect(alias)['Id']!=old)
            volume=token+'-data';call('volume','create',volume);resources.append(('volume',volume))
            name=token+'-app';resources.append(('container',name))
            args=['run','-d','--name',name,'--read-only','--tmpfs','/tmp','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','96m','--cpus','.5','--mount','type=volume,src='+volume+',dst=/data','-p','127.0.0.1::8000',runtime]
            call(*args);wait(lambda:inspect(name)['State']['Health']['Status']=='healthy')
            check('service runs as nonroot PID one',request(name,'/identity')=={'uid':65532,'pid':1})
            config=inspect(name)
            check('engine records memory and CPU limits',config['HostConfig']['Memory']==96*1024*1024 and config['HostConfig']['NanoCpus']==500000000)
            caps=call('exec',name,'python','-c',"print(next(x for x in open('/proc/self/status') if x.startswith('CapEff:')).split()[1])").stdout.strip()
            check('effective capability set is empty',int(caps,16)==0)
            refusal=call('exec','-u','0',name,'python','-c',"open('/app/forbidden','w').write('x')",ok=False)
            check('root filesystem refuses write even from explicit root exec',refusal.returncode!=0 and 'Read-only file system' in refusal.stderr)
            ports=config['NetworkSettings']['Ports']['8000/tcp'];check('published binding restricted to loopback',ports and all(p['HostIp']=='127.0.0.1' for p in ports))
            # Colima host forwarding is a separate measured path.
            port=ports[0]['HostPort']
            wait(lambda: _host_ready(port))
            check('owned host loopback reaches published service',_host_ready(port))
            check('POST increments stored counter',request(name,'/increment','POST')['count']==1)
            call('stop','-t','5',name);state=inspect(name)['State'];logs=call('logs',name).stdout
            check('exec-form PID one handles SIGTERM and closes listener',state['ExitCode']==0 and 'received SIGTERM' in logs and 'closed listener' in logs)
            call('rm',name);call(*args);wait(lambda:inspect(name)['State']['Health']['Status']=='healthy')
            check('named volume survives container replacement',request(name,'/count')['count']==1)
            call('exec',name,'python','-c',"from pathlib import Path; Path('/tmp/fail-health').touch()")
            wait(lambda:inspect(name)['State']['Health']['Status']=='unhealthy')
            check('unhealthy healthcheck does not stop or restart container',inspect(name)['State']['Running'] and inspect(name)['RestartCount']==0)
            check('failed health command has nonzero exit code',any(x['ExitCode']!=0 for x in inspect(name)['State']['Health']['Log']))
            call(*compose,'config','--quiet')
            call(*compose,'up','-d')
            probe=json.loads(call(*compose,'ps','--all','--format','json','probe').stdout)
            # Compose may return one JSON object or a list depending on CLI version.
            if isinstance(probe,list):probe=probe[0]
            probeid=probe['ID'];wait(lambda:not inspect(probeid)['State']['Running'])
            check('Compose health-conditioned probe exits successfully',inspect(probeid)['State']['ExitCode']==0 and 'true' in call('logs',probeid).stdout)
            appid=call(*compose,'ps','-q','app').stdout.strip();appstate=inspect(appid)['State'];probestate=inspect(probeid)['State']
            healthy=[datetime.fromisoformat(x['End'].replace('Z','+00:00')) for x in appstate['Health']['Log'] if x['ExitCode']==0]
            started=datetime.fromisoformat(probestate['StartedAt'].replace('Z','+00:00'))
            check('Compose probe starts after an actual successful healthcheck',healthy and min(healthy)<=started)
            check('runtime stage excludes builder context extras',call('exec',name,'test','!','-e','/app/fixture.txt').returncode==0)
            result={'checks':len(passed),'passed':passed,'base':base,'image_id':image['Id'],'engine':json.loads(call('version','--format','{{json .Server}}').stdout)['Version'],'compose':call('compose','version','--short').stdout.strip(),'architecture':image['Architecture'],'python':call('run','--rm',runtime,'python','--version').stdout.strip(),'scope':'Owned disposable Linux Docker context; fake secret only; saved-image layer search, local builds/runtime/health/Compose/storage. No production server, real credentials, registry push, multiarch execution, host-OOM test, hostile escape, crash durability, rootless engine or Kubernetes execution.'}
        finally:
            call(*compose,'down','--volumes','--remove-orphans',ok=False)
            for kind,value in reversed(resources):call(kind,'rm','-f',value,ok=False)
            for tag in images:call('image','rm','-f',tag,ok=False)
        return result


def _host_ready(port):
    try:
        with urllib.request.urlopen('http://127.0.0.1:'+port+'/healthz',timeout=1) as response:
            return response.status==200
    except Exception:return False


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--context',required=True);parser.add_argument('--base',required=True)
    args=parser.parse_args();print(json.dumps(run(args.context,args.base),indent=2))
