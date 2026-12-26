"""Run endpoint/exposure experiments only against an explicitly owned disposable VM."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import time
import uuid


class Lesson:
    def __init__(self, context, image):
        if not context.startswith('colima-tech-dockernet-'):
            raise ValueError('requires an owned colima-tech-dockernet-* VM/context')
        self.docker = ['docker', '--context', context]
        self.image = image
        self.prefix = 'dockernet-' + uuid.uuid4().hex[:8]
        self.containers = []
        self.networks = []
        self.passed = []
        self.observations = {}
        self.compose_file = Path(__file__).parent / 'docker-network-lab/compose.yaml'
        self.compose_project = self.prefix + '-compose'
        self.env = dict(os.environ, LESSON_IMAGE=image)
        self.compose_started = False

    def run(self, *args, ok=True, env=None):
        p = subprocess.run(self.docker + list(args), text=True, capture_output=True,
                           timeout=45, env=env)
        if ok and p.returncode:
            raise RuntimeError(p.stderr + p.stdout)
        return p

    def check(self, condition, description):
        if not condition:
            raise AssertionError(description)
        self.passed.append(description)

    def network(self, suffix, *args):
        name = self.prefix + '-' + suffix
        self.networks.append(name)
        self.run('network', 'create', *args, name)
        return name

    def start(self, suffix, *args, command=()):
        name = self.prefix + '-' + suffix
        self.containers.append(name)
        dns = [] if any(str(x).startswith('container:') for x in args) else ['--dns', '127.0.0.1']
        self.run('run', '-d', '--name', name, '--cap-drop', 'ALL', *dns,
                 *args, self.image, *command)
        return name

    def inspect(self, name):
        return json.loads(self.run('inspect', name).stdout)[0]

    def execute(self, container, code, *args):
        return self.run('exec', container, 'python', '-c', code, *args).stdout.strip()

    def get(self, container, host, port=8080):
        code = '''import http.client,json,sys
c=http.client.HTTPConnection(sys.argv[1],int(sys.argv[2]),timeout=.7)
try:
 c.request('GET','/')
 r=c.getresponse()
 print(json.dumps({'status':r.status,'body':json.loads(r.read())}))
finally:c.close()
'''
        return json.loads(self.execute(container, code, host, str(port)))

    def reachable(self, container, host, port=8080):
        code = '''import socket,sys
try:
 with socket.create_connection((sys.argv[1],int(sys.argv[2])),timeout=.4):pass
except OSError:print('unreachable')
else:print('reachable')
'''
        return self.execute(container, code, host, str(port)) == 'reachable'

    def wait(self, container):
        for _ in range(40):
            if self.reachable(container, '127.0.0.1'):
                return
            time.sleep(.1)
        raise AssertionError('fixture did not listen: ' + self.run('logs', container).stdout)

    def address(self, name, network):
        return self.inspect(name)['NetworkSettings']['Networks'][network]['IPAddress']

    def resolve(self, client, name):
        return json.loads(self.execute(client, '''import json,socket,sys
print(json.dumps(sorted({x[4][0] for x in socket.getaddrinfo(sys.argv[1],8080,socket.AF_INET,socket.SOCK_STREAM)})))
''', name))

    def compose(self, *args, ok=True):
        return self.run('compose', '-p', self.compose_project, '-f', str(self.compose_file),
                        *args, env=self.env, ok=ok)

    def exercise(self):
        existing = json.loads(self.run('info', '--format', '{{json .}}').stdout)
        self.observations['engine'] = existing['ServerVersion']
        self.observations['compose'] = self.run('compose', 'version', '--short').stdout.strip()
        front = self.network('front', '--subnet', '10.254.47.0/24')
        back = self.network('back')
        internal = self.network('internal', '--internal')
        self.check(json.loads(self.run('network', 'inspect', front).stdout)[0]['Driver'] == 'bridge',
                   'user-defined network is an actual bridge driver network')
        client = self.start('client', '--network', front, command=('python', '-c', 'import time;time.sleep(3600)'))
        server = self.start('server', '--network', front, '--network-alias', 'lesson-api', '-e', 'LESSON_ID=first')
        self.wait(server)
        self.check(not self.inspect(server)['HostConfig']['PortBindings'],
                   'EXPOSE metadata alone creates no host port binding')
        self.check(self.resolve(client, 'lesson-api') == [self.address(server, front)],
                   'user-defined network alias resolves to the actual attached endpoint')
        self.check(self.get(client, 'lesson-api')['body']['identity'] == 'first',
                   'same-network peer reaches the unpublished listening port')
        resolver = self.execute(client, "print(open('/etc/resolv.conf').read())")
        self.check('127.0.0.11' in resolver, 'custom-network client uses the embedded resolver address')
        default = self.start('default', '--network', 'bridge', command=('python', '-c', 'import time;time.sleep(3600)'))
        self.check('127.0.0.11' not in self.execute(default, "print(open('/etc/resolv.conf').read())"),
                   'tested default bridge does not inject the custom-network embedded resolver')
        self.check(not self.reachable(default, self.address(server, front)),
                   'tested default-bridge peer cannot directly reach this other bridge endpoint')
        loop = self.start('loop', '--network', front, '--network-alias', 'loop-only', '-e', 'BIND_ADDRESS=127.0.0.1')
        self.wait(loop)
        self.check(self.get(loop, '127.0.0.1')['status'] == 200,
                   'loopback-bound fixture is reachable inside its own network namespace')
        self.check(not self.reachable(client, 'loop-only'),
                   'loopback listener is not exposed on the container bridge address')
        shared = self.start('shared', '--network', 'container:' + loop,
                            command=('python', '-c', 'import time;time.sleep(3600)'))
        self.check(self.get(shared, '127.0.0.1')['status'] == 200,
                   'container network mode shares the target loopback listener')
        inode = "import os;print(os.readlink('/proc/self/ns/net'))"
        self.check(self.execute(shared, inode) == self.execute(loop, inode),
                   'two containers can share the same network namespace inode')
        self.check(self.execute(client, inode) != self.execute(server, inode),
                   'ordinary bridge containers have distinct network namespace inodes')
        isolated = self.start('none', '--network', 'none', command=('python', '-c', 'import time;time.sleep(3600)'))
        devices = json.loads(self.execute(isolated, "import os,json;print(json.dumps(os.listdir('/sys/class/net')))"))
        self.check(devices == ['lo'], 'none driver fixture has only loopback rather than an external interface')
        outside = self.start('back-client', '--network', back, command=('python', '-c', 'import time;time.sleep(3600)'))
        self.check(not self.reachable(outside, self.address(server, front)),
                   'separate bridge peer cannot directly reach the tested endpoint before attachment')
        self.run('network', 'connect', '--alias', 'back-api', back, server)
        self.check(self.get(outside, 'back-api')['body']['identity'] == 'first',
                   'attaching a second network makes its endpoint reachable to that network')
        self.run('network', 'disconnect', back, server)
        self.check(back not in self.inspect(server)['NetworkSettings']['Networks'],
                   'disconnect removes the container endpoint from that network')
        internal_server = self.start('internal-server', '--network', internal, '--network-alias', 'inside')
        internal_client = self.start('internal-client', '--network', internal,
                                     command=('python', '-c', 'import time;time.sleep(3600)'))
        self.wait(internal_server)
        self.check(self.get(internal_client, 'inside')['status'] == 200,
                   'internal network still permits its attached peers to communicate')
        routes = self.execute(internal_client, "print(open('/proc/net/route').read())")
        self.check(all(line.split()[1] != '00000000' for line in routes.splitlines()[1:] if line.strip()),
                   'internal-only fixture has no IPv4 default route')
        host = self.start('host-client', '--network', 'host', command=('python', '-c', 'import time;time.sleep(3600)'))
        self.check(self.get(host, self.address(internal_server, internal))['status'] == 200,
                   'Docker-host network can reach this internal bridge endpoint')
        published = self.start('published', '--network', front, '-p', '127.0.0.1::8080', '-e', 'LESSON_ID=published')
        self.wait(published)
        binding = self.inspect(published)['NetworkSettings']['Ports']['8080/tcp'][0]
        self.observations['publication'] = binding
        self.check(binding['HostIp'] == '127.0.0.1' and int(binding['HostPort']) > 0,
                   'publication records an explicit loopback host IP and allocated TCP port')
        self.check(self.get(host, '127.0.0.1', int(binding['HostPort']))['body']['identity'] == 'published',
                   'published endpoint is reachable on the Docker VM host loopback')
        self.check(not self.reachable(client, '127.0.0.1', int(binding['HostPort'])),
                   'a peer container localhost does not mean the Docker host published address')
        rival = self.prefix + '-conflict'
        self.containers.append(rival)
        result = self.run('run', '-d', '--name', rival, '--network', front,
                          '-p', '127.0.0.1:' + binding['HostPort'] + ':8080', self.image, ok=False)
        self.check(result.returncode != 0, 'two publications cannot own the same tested host TCP binding')
        old = self.address(server, front)
        self.run('rm', '--force', server)
        held = self.start('hold-old-address', '--network', front, '--ip', old,
                          command=('python', '-c', 'import time;time.sleep(3600)'))
        replacement = self.start('replacement', '--network', front, '--network-alias', 'lesson-api', '-e', 'LESSON_ID=second')
        self.wait(replacement)
        new = self.address(replacement, front)
        self.observations['replacement_addresses'] = {'old': old, 'new': new}
        self.check(new != old and self.resolve(client, 'lesson-api') == [new],
                   'fresh service-name lookup follows the replacement endpoint at a different address')
        self.check(self.get(client, 'lesson-api')['body']['identity'] == 'second',
                   'new connection reaches replacement service identity')
        self.check(not self.reachable(client, old),
                   'retained old address does not identify the replacement service')
        normalized = json.loads(self.compose('config', '--format', 'json').stdout)
        self.check(normalized['networks']['back']['internal'] is True,
                   'Compose parses the source topology with an internal back network')
        self.compose_started = True
        self.compose('up', '-d', '--pull', 'never')
        ids = {service: self.compose('ps', '-q', service).stdout.strip() for service in ['edge', 'api', 'store']}
        for name in ids.values():
            self.wait(name)
        self.check(self.get(ids['edge'], 'api')['body']['identity'] == 'api',
                   'actual Compose front network resolves and connects edge to api')
        self.check(self.get(ids['api'], 'store')['body']['identity'] == 'store-fixture',
                   'actual dual-attached Compose api connects to the back service')
        store_ip = next(iter(self.inspect(ids['store'])['NetworkSettings']['Networks'].values()))['IPAddress']
        self.check(not self.reachable(ids['edge'], store_ip),
                   'actual front-only Compose edge cannot directly connect to tested back endpoint')
        self.check(self.inspect(ids['api'])['HostConfig']['PortBindings'] == {},
                   'Compose inter-service traffic requires no published host port')

    def cleanup(self):
        if self.compose_started:
            self.compose('down', '--remove-orphans', ok=False)
        for name in reversed(self.containers):
            self.run('rm', '--force', name, ok=False)
        for name in reversed(self.networks):
            self.run('network', 'rm', name, ok=False)
        remaining = self.run('ps', '-a', '--filter', 'name=' + self.prefix, '--format', '{{.Names}}').stdout.strip()
        if remaining:
            raise RuntimeError('owned containers remain: ' + remaining)
        remaining_networks = self.run('network', 'ls', '--filter', 'name=' + self.prefix, '--format', '{{.Name}}').stdout.strip()
        if remaining_networks:
            raise RuntimeError('owned networks remain: ' + remaining_networks)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--context', required=True)
    p.add_argument('--image', required=True)
    args = p.parse_args()
    lesson = Lesson(args.context, args.image)
    try:
        lesson.exercise()
    finally:
        lesson.cleanup()
    print(json.dumps({'checks': len(lesson.passed), 'passed': lesson.passed,
                      'observations': lesson.observations,
                      'scope': 'Actual Linux Docker bridge/namespace/loopback/Compose endpoints in an owned disposable VM. No external destinations,LAN reachability,rootless/Desktop/Swarm/multi-host/macvlan/IPv6/native nftables/performance certification. Older tested Engine27.4.0 does not prove current Engine29+ behavior or external loopback isolation.',
                      'cleanup': 'Only unique owned containers,Compose project and networks removed;verified none remain. VM owner removes the disposable VM afterward.'}, indent=2))


if __name__ == '__main__':
    main()
