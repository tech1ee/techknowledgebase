"""Native Service/DNS/readiness contrasts on an explicitly owned kind cluster."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlparse
import uuid


def run(kubeconfig, context, image):
    if not context.startswith('kind-tech-kubenet-'):
        raise ValueError('requires separately owned kind-tech-kubenet-* cluster')
    prefix = ['kubectl', '--kubeconfig', str(Path(kubeconfig).resolve()), '--context', context]
    env = dict(os.environ)
    env.pop('KUBECONFIG', None)
    namespace = 'network-lesson-' + uuid.uuid4().hex[:8]
    clientns = namespace + '-client'
    passed, observations = [], {}
    fixture = Path(__file__).parent / 'kubernetes-network-lab'

    def raw(*args, payload=None, ok=True):
        p = subprocess.run(prefix + list(args), env=env, input=payload, text=True,
                           capture_output=True, timeout=45)
        if ok and p.returncode:
            raise RuntimeError(p.stderr + p.stdout)
        return p

    config = json.loads(raw('config', 'view', '--minify', '-o', 'json').stdout)
    if urlparse(config['clusters'][0]['cluster']['server']).hostname not in {'127.0.0.1', 'localhost', '::1'}:
        raise ValueError('requires owned loopback cluster API')

    def k(*args, **kwargs):
        return raw('-n', namespace, *args, **kwargs)

    def get(kind, name=None):
        return json.loads(k('get', kind, *([name] if name else []), '-o', 'json').stdout)

    def apply(obj):
        return k('apply', '--validate=strict', '-f', '-', payload=json.dumps(obj))

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
        print('PASS ' + name, file=sys.stderr, flush=True)

    def wait(fn, timeout=90):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                if fn():
                    return
            except RuntimeError:
                # API/dataplane convergence can temporarily refuse fixture requests.
                pass
            time.sleep(.4)
        raise AssertionError('convergence timeout')

    def pods():
        return [p for p in get('pods')['items'] if p['metadata'].get('labels', {}).get('app') == 'network-lesson']

    def ready(p):
        return any(c['type'] == 'Ready' and c['status'] == 'True' for c in p['status'].get('conditions', []))

    def endpoints(service):
        return [e for s in get('endpointslices')['items']
                if s['metadata']['labels'].get('kubernetes.io/service-name') == service
                for e in (s.get('endpoints') or [])]

    def execute(pod, code, *args, ns=clientns):
        return raw('-n', ns, 'exec', pod, '--', 'python', '-c', code, *args).stdout.strip()

    def resolve(host):
        return json.loads(execute('client', "import socket,json,sys;print(json.dumps(sorted({x[4][0] for x in socket.getaddrinfo(sys.argv[1],80,socket.AF_INET,socket.SOCK_STREAM)})))", host))

    def request(host, port=80, path='/', method='GET'):
        code = '''import http.client,json,sys
c=http.client.HTTPConnection(sys.argv[1],int(sys.argv[2]),timeout=3)
try:
 c.request(sys.argv[4],sys.argv[3],body=b'')
 r=c.getresponse();print(json.dumps({'status':r.status,'body':json.loads(r.read())}))
finally:c.close()
'''
        return json.loads(execute('client', code, host, str(port), path, method))

    stream = None
    try:
        raw('create', 'namespace', namespace)
        raw('create', 'namespace', clientns)
        observations['versions'] = json.loads(raw('version', '-o', 'json').stdout)
        observations['network_daemonsets'] = [x['metadata']['name'] for x in json.loads(raw('-n', 'kube-system', 'get', 'daemonsets', '-o', 'json').stdout)['items']]
        observations['kube_proxy_config'] = json.loads(raw('-n', 'kube-system', 'get', 'configmap', 'kube-proxy', '-o', 'json').stdout)['data']['config.conf']
        security = {'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}, 'runAsNonRoot': True, 'runAsUser': 65532, 'seccompProfile': {'type': 'RuntimeDefault'}}
        app = {'name': 'app', 'image': image, 'imagePullPolicy': 'Never', 'ports': [{'name': 'http', 'containerPort': 8000}], 'env': [{'name': 'POD_NAME', 'valueFrom': {'fieldRef': {'fieldPath': 'metadata.name'}}}, {'name': 'POD_UID', 'valueFrom': {'fieldRef': {'fieldPath': 'metadata.uid'}}}], 'securityContext': security, 'readinessProbe': {'httpGet': {'path': '/readyz', 'port': 'http'}, 'periodSeconds': 1, 'failureThreshold': 1}}
        sidecar = {'name': 'sidecar', 'image': image, 'imagePullPolicy': 'Never', 'command': ['python', '-c', 'import time;time.sleep(3600)'], 'securityContext': security}
        apply({'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': 'lesson'}, 'spec': {'replicas': 2, 'selector': {'matchLabels': {'app': 'network-lesson'}}, 'template': {'metadata': {'labels': {'app': 'network-lesson'}}, 'spec': {'automountServiceAccountToken': False, 'containers': [app, sidecar]}}}})
        client = {'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': 'client', 'namespace': clientns, 'labels': {'role': 'client'}}, 'spec': {'automountServiceAccountToken': False, 'containers': [dict(sidecar, name='client')]}}
        raw('apply', '-f', '-', payload=json.dumps(client))
        wait(lambda: len(pods()) == 2 and all(ready(p) for p in pods()))
        raw('-n', clientns, 'wait', '--for=condition=Ready', 'pod/client', '--timeout=90s')
        first = pods()[0]
        pod_name = first['metadata']['name']
        ip = first['status']['podIP']
        addresses = {p['status']['podIP'] for p in pods()}
        check('two ordinary fixture Pods receive distinct addresses', len(addresses) == 2)
        local = json.loads(k('exec', pod_name, '-c', 'sidecar', '--', 'python', '-c', "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8000').read().decode())").stdout)
        check('sidecar reaches app through the same Pod localhost', local['pod'] == pod_name)
        inode = "import os;print(os.readlink('/proc/self/ns/net'))"
        app_ns = k('exec', pod_name, '-c', 'app', '--', 'python', '-c', inode).stdout.strip()
        side_ns = k('exec', pod_name, '-c', 'sidecar', '--', 'python', '-c', inode).stdout.strip()
        check('containers in the same Pod share a network namespace inode', app_ns == side_ns)
        check('cross-namespace client reaches direct Pod address in this default network', request(ip, 8000)['body']['pod'] == pod_name)
        service = json.loads((fixture / 'service.json').read_text())
        apply(service)
        wait(lambda: len(endpoints('lesson')) == 2 and all(e['conditions'].get('ready') for e in endpoints('lesson')))
        svc = get('service', 'lesson')
        vip, uid = svc['spec']['clusterIP'], svc['metadata']['uid']
        fqdn = 'lesson.' + namespace + '.svc.cluster.local'
        check('normal Service DNS returns ClusterIP rather than Pod address set', resolve(fqdn) == [vip] and vip not in addresses)
        wait(lambda: request(fqdn)['status'] == 200)
        check('Service HTTP reaches one selected Pod on named targetPort', request(fqdn)['body']['pod'] in {p['metadata']['name'] for p in pods()})
        slices = [s for s in get('endpointslices')['items'] if s['metadata']['labels'].get('kubernetes.io/service-name') == 'lesson']
        check('EndpointSlice port resolves the named targetPort to 8000', all(s['ports'][0]['port'] == 8000 for s in slices))
        check('Service controller owns the selector-derived EndpointSlice', all(any(o['uid'] == uid for o in s['metadata']['ownerReferences']) for s in slices))
        headless = copy.deepcopy(service)
        headless['metadata']['name'] = 'headless'
        headless['spec']['clusterIP'] = 'None'
        apply(headless)
        wait(lambda: len(endpoints('headless')) == 2)
        check('headless Service DNS returns endpoint addresses without a ClusterIP', set(resolve('headless.' + namespace + '.svc.cluster.local')) == addresses)
        all_endpoints = copy.deepcopy(headless)
        all_endpoints['metadata']['name'] = 'all-endpoints'
        all_endpoints['spec']['publishNotReadyAddresses'] = True
        apply(all_endpoints)
        # Keep one actual HTTP/1.1 socket open while endpoint readiness changes.
        code = '''import http.client,json,sys
c=http.client.HTTPConnection(sys.argv[1],80,timeout=10)
c.request('GET','/');r=c.getresponse();first=json.loads(r.read());fileno=c.sock.fileno()
print(json.dumps(first),flush=True)
sys.stdin.readline()
c.request('GET','/');r=c.getresponse();second=json.loads(r.read())
print(json.dumps({'first':first,'second':second,'same_fd':c.sock.fileno()==fileno}),flush=True)
c.close()
'''
        stream = subprocess.Popen(prefix + ['-n', clientns, 'exec', '-i', 'client', '--', 'python', '-u', '-c', code, fqdn], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        selected = json.loads(stream.stdout.readline())
        target = next(p for p in pods() if p['metadata']['name'] == selected['pod'])
        target_ip = target['status']['podIP']
        request(target_ip, 8000, '/not-ready', 'POST')
        wait(lambda: sum(e['conditions'].get('ready') is True for e in endpoints('lesson')) == 1)
        check('readiness failure changes endpoint eligibility without deleting the Pod', get('pod', selected['pod'])['metadata']['uid'] == selected['uid'])
        stream.stdin.write('continue\n');stream.stdin.flush()
        retained = json.loads(stream.stdout.readline())
        stream.wait(timeout=15)
        check('existing HTTP connection still reaches the now-unready Pod', retained['same_fd'] and retained['first']['uid'] == retained['second']['uid'])
        check('direct Pod request can still reach an unready application listener', request(target_ip, 8000)['body']['uid'] == selected['uid'])
        results = [request(fqdn)['body']['pod'] for _ in range(6)]
        check('fresh Service connections select only the remaining ready endpoint here', selected['pod'] not in results)
        headfqdn = 'headless.' + namespace + '.svc.cluster.local'
        wait(lambda: set(resolve(headfqdn)) == addresses - {target_ip})
        check('ordinary headless DNS excludes the unready endpoint after convergence', set(resolve(headfqdn)) == addresses - {target_ip})
        check('publishNotReadyAddresses headless DNS retains the unready address', set(resolve('all-endpoints.' + namespace + '.svc.cluster.local')) == addresses)
        request(target_ip, 8000, '/ready', 'POST')
        wait(lambda: all(e['conditions'].get('ready') for e in endpoints('lesson')))
        check('readiness recovery restores both selected endpoints', len(endpoints('lesson')) == 2)
        k('patch', 'service', 'lesson', '--type=merge', '-p', json.dumps({'spec': {'selector': {'app': 'does-not-exist'}}}))
        wait(lambda: endpoints('lesson') == [])
        check('selector mismatch leaves the Service identity and ClusterIP intact', get('service', 'lesson')['metadata']['uid'] == uid and get('service', 'lesson')['spec']['clusterIP'] == vip)
        check('DNS can still resolve a normal Service with no endpoints', resolve(fqdn) == [vip])
        k('patch', 'service', 'lesson', '--type=merge', '-p', json.dumps({'spec': {'selector': {'app': 'network-lesson'}}}))
        wait(lambda: len(endpoints('lesson')) == 2)
        check('correcting selector restores HTTP through the same Service', request(fqdn)['status'] == 200)
        apply({'apiVersion': 'v1', 'kind': 'Service', 'metadata': {'name': 'alias'}, 'spec': {'type': 'ExternalName', 'externalName': fqdn}})
        check('ExternalName resolver follows an alias to the existing Service address', resolve('alias.' + namespace + '.svc.cluster.local') == [vip])
        check('ExternalName Service has no allocated ClusterIP or selected EndpointSlices', not get('service', 'alias')['spec'].get('clusterIP') and endpoints('alias') == [])
        manual = copy.deepcopy(service)
        manual['metadata']['name'] = 'manual'
        del manual['spec']['selector']
        apply(manual)
        check('selectorless Service does not synthesize endpoints from all Pods', endpoints('manual') == [])
        apply({'apiVersion': 'discovery.k8s.io/v1', 'kind': 'EndpointSlice', 'metadata': {'name': 'manual-target', 'labels': {'kubernetes.io/service-name': 'manual', 'endpointslice.kubernetes.io/managed-by': 'owned-runner.learning.example'}}, 'addressType': 'IPv4', 'ports': [{'name': 'http', 'protocol': 'TCP', 'port': 8000}], 'endpoints': [{'addresses': [ip], 'conditions': {'ready': True}}]})
        wait(lambda: request('manual.' + namespace + '.svc.cluster.local')['body']['pod'] == pod_name)
        check('explicitly managed EndpointSlice supplies a selectorless Service target', True)
        nodeport = copy.deepcopy(service)
        nodeport['metadata']['name'] = 'nodeport'
        nodeport['spec']['type'] = 'NodePort'
        apply(nodeport)
        np = get('service', 'nodeport')['spec']['ports'][0]['nodePort']
        nodes = json.loads(raw('get', 'nodes', '-o', 'json').stdout)['items']
        node_ip = next(a['address'] for a in nodes[0]['status']['addresses'] if a['type'] == 'InternalIP')
        wait(lambda: request(node_ip, np)['status'] == 200)
        check('allocated NodePort works from the owned in-cluster client to this node', True)
        loadbalancer = copy.deepcopy(service)
        loadbalancer['metadata']['name'] = 'unprovisioned-lb'
        loadbalancer['spec']['type'] = 'LoadBalancer'
        apply(loadbalancer)
        check('LoadBalancer API object alone has no external address in this cluster', not get('service', 'unprovisioned-lb').get('status', {}).get('loadBalancer', {}).get('ingress'))
        policy = {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': 'deny-ingress'}, 'spec': {'podSelector': {}, 'policyTypes': ['Ingress'], 'ingress': []}}
        apply(policy)
        check('default-deny ingress policy is accepted by the API', get('networkpolicy', 'deny-ingress')['spec'].get('ingress', []) == [])
        def reachable(host, port=80):
            code = '''import socket,sys
try:
 with socket.create_connection((sys.argv[1],int(sys.argv[2])),timeout=.8):pass
except OSError:print('denied')
else:print('connected')
'''
            return execute('client', code, host, str(port)) == 'connected'
        wait(lambda: not reachable(fqdn))
        check('accepted ingress deny actually blocks fresh Service connections here', not reachable(fqdn))
        check('same ingress deny blocks direct Pod connections here', not reachable(ip, 8000))
        raw('label', 'namespace', clientns, 'lesson-client=allowed')
        allow = {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': 'allow-owned-client'}, 'spec': {'podSelector': {'matchLabels': {'app': 'network-lesson'}}, 'policyTypes': ['Ingress'], 'ingress': [{'from': [{'namespaceSelector': {'matchLabels': {'lesson-client': 'allowed'}}, 'podSelector': {'matchLabels': {'role': 'client'}}}], 'ports': [{'protocol': 'TCP', 'port': 8000}]}]}}
        apply(allow)
        wait(lambda: reachable(fqdn) and reachable(ip, 8000))
        check('additive allow restores matching namespace AND Pod peer traffic', request(fqdn)['status'] == 200)
        raw('-n', clientns, 'label', 'pod', 'client', 'role=outsider', '--overwrite')
        wait(lambda: not reachable(fqdn))
        check('matching namespace alone does not satisfy combined peer selectors', not reachable(fqdn))
        raw('-n', clientns, 'label', 'pod', 'client', 'role=client', '--overwrite')
        wait(lambda: reachable(fqdn))
        check('restoring matching Pod label restores allowed traffic', request(fqdn)['status'] == 200)
        raw('label', 'namespace', clientns, 'lesson-client=outsider', '--overwrite')
        wait(lambda: not reachable(fqdn))
        check('matching Pod label alone does not satisfy combined namespace selector', not reachable(fqdn))
        raw('label', 'namespace', clientns, 'lesson-client=allowed', '--overwrite')
        wait(lambda: reachable(fqdn))
        check('restoring namespace label restores allowed traffic', request(fqdn)['status'] == 200)
        k('delete', 'networkpolicy', 'allow-owned-client')
        wait(lambda: not reachable(fqdn))
        check('removing additive allow exposes the still-active deny baseline', not reachable(fqdn))
        k('delete', 'networkpolicy', 'deny-ingress')
        wait(lambda: reachable(fqdn))
        check('removing owned ingress policies restores baseline reachability', request(fqdn)['status'] == 200)
        example = json.loads((fixture / 'policy.json').read_text())
        validated = raw('-n', clientns, 'apply', '--dry-run=server', '--validate=strict', '-f', '-', payload=json.dumps(example))
        check('AND-combined DNS peer example passes strict API dry-run only', validated.returncode == 0)
        observations.update({'namespace': namespace, 'clusterIP': vip, 'pod_addresses': sorted(addresses), 'retained_connection': retained, 'fresh_connections_while_unready': results, 'nodePort': np, 'node_internal_address': node_ip})
    finally:
        if stream and stream.poll() is None:
            stream.kill();stream.communicate(timeout=10)
        raw('delete', 'namespace', namespace, clientns, '--wait=true', '--timeout=90s', ok=False)
    return {'checks': len(passed), 'passed': passed, 'observations': observations,
            'scope': 'Actual one-node kind Service/EndpointSlice/DNS/HTTP1.1/readiness/NodePort behavior. Observed owned cluster enforces ingress deny/additive allow/combined selectors under label and policy changes;DNS egress policy is API-dry-run only. No general policy conformance,CNI migration,multi-node path,cloud LB,Gateway/Ingress/mesh,IPv6,external reachability,production drain or performance claim.',
            'cleanup': 'Owned namespaces deleted and held kubectl exec process ended;cluster owner removes VM/cluster/private credentials afterward.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--kubeconfig', required=True)
    p.add_argument('--context', required=True)
    p.add_argument('--image', required=True)
    args = p.parse_args()
    print(json.dumps(run(args.kubeconfig, args.context, args.image), indent=2))
