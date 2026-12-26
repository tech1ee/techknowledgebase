"""Mutates ONLY a fresh privileged container in an explicitly owned disposable VM.

Container must have --network none and TECH_OWNED_LINK_LAB=1. No host network,
Docker socket,credentials or host /proc mounts belong in this exercise.
"""
from pathlib import Path
import json
import os
import platform
import select
import subprocess
import sys
import tempfile

def run():
    if os.environ.get('TECH_OWNED_LINK_LAB') != '1' or platform.system() != 'Linux' or os.geteuid() != 0:
        raise RuntimeError('requires the explicitly owned Linux container lesson')

    def cmd(*args, ok=True):
        p = subprocess.run(args, capture_output=True, text=True, timeout=20)
        if ok and p.returncode:
            raise AssertionError((args, p.stdout, p.stderr))
        return p

    def ip(*args, **kw):
        return cmd('ip', *args, **kw)

    def ns(name, *args, **kw):
        return ip('netns', 'exec', name, *args, **kw)

    def ni(name, *args, **kw):
        return ns(name, 'ip', *args, **kw)
    if {i['ifname'] for i in json.loads(ip('-j', 'link', 'show').stdout)} != {'lo'}:
        raise RuntimeError('initial namespace must have only loopback: use --network none')
    if ip('netns', 'list').stdout.strip():
        raise RuntimeError('refuse existing namespaces')
    passed = []
    owned = []
    evidence = {}

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
        print('PASS ' + name, file=sys.stderr, flush=True)

    def ping(source, destination, *args, ok=True):
        return ns(source, 'ping', '-n', '-c', '1', '-W', '2', *args, destination, ok=ok)

    def forward(name, key, value):
        ns(name, 'python', '-c', 'from pathlib import Path;Path(' + repr('/proc/sys/' + key.replace('.', '/')) + ').write_text(' + repr(str(value)) + ')')
    try:
        for name in ['a', 'p', 'q', 'r', 'b']:
            ip('netns', 'add', name)
            owned.append(name)
            ni(name, 'link', 'set', 'lo', 'up')
        ip('link', 'add', 'br0', 'type', 'bridge', 'vlan_filtering', '1', 'vlan_default_pvid', '0', 'stp_state', '0')
        ip('link', 'set', 'br0', 'up')
        for name, port, iface, mac, vid, address in [('a', 'va', 'a0', '02:00:00:00:00:02', '10', '192.0.2.2/24'), ('p', 'vp', 'p0', '02:00:00:00:00:03', '10', '192.0.2.3/24'), ('q', 'vq', 'q0', '02:00:00:00:00:04', '20', '192.0.2.4/24'), ('r', 'vr', 'r0', '02:00:00:00:00:01', '10', '192.0.2.1/24')]:
            ip('link', 'add', port, 'type', 'veth', 'peer', 'name', iface)
            ip('link', 'set', iface, 'netns', name)
            ip('link', 'set', port, 'master', 'br0')
            ip('link', 'set', port, 'up')
            cmd('bridge', 'vlan', 'add', 'dev', port, 'vid', vid, 'pvid', 'untagged')
            ni(name, 'link', 'set', iface, 'address', mac)
            ni(name, 'link', 'set', iface, 'up')
            ni(name, 'addr', 'add', address, 'dev', iface)
        ip('link', 'add', 'r1', 'type', 'veth', 'peer', 'name', 'b0')
        ip('link', 'set', 'r1', 'netns', 'r')
        ip('link', 'set', 'b0', 'netns', 'b')
        for name, iface, mac, address in [('r', 'r1', '02:00:00:00:01:01', '198.51.100.1/24'), ('b', 'b0', '02:00:00:00:01:02', '198.51.100.2/24')]:
            ni(name, 'link', 'set', iface, 'address', mac)
            ni(name, 'link', 'set', iface, 'up')
            ni(name, 'addr', 'add', address, 'dev', iface)
        ni('a', 'route', 'add', 'default', 'via', '192.0.2.1')
        ni('b', 'route', 'add', 'default', 'via', '198.51.100.1')
        check('same-VLAN peers communicate over actual Linux bridge', ping('a', '192.0.2.3').returncode == 0)
        fdb = json.loads(cmd('bridge', '-j', 'fdb', 'show', 'br', 'br0').stdout)
        check('bridge learns peer source MAC with port and VLAN', any((e.get('mac') == '02:00:00:00:00:03' and e.get('ifname') == 'vp' and (e.get('vlan') == 10) for e in fdb)))
        check('different VLAN blocks direct link reachability despite same IPv4 subnet', ping('a', '192.0.2.4', ok=False).returncode != 0)
        cmd('bridge', 'vlan', 'del', 'dev', 'vq', 'vid', '20')
        cmd('bridge', 'vlan', 'add', 'dev', 'vq', 'vid', '10', 'pvid', 'untagged')
        ni('a', 'neigh', 'flush', 'dev', 'a0')
        ni('q', 'neigh', 'flush', 'dev', 'q0')
        check('changing port membership restores intended same-link reachability', ping('a', '192.0.2.4').returncode == 0)
        forward('r', 'net.ipv4.ip_forward', 0)
        check('routes alone do not enable router forwarding', ping('a', '198.51.100.2', ok=False).returncode != 0)
        forward('r', 'net.ipv4.ip_forward', 1)
        check('explicit forwarding and return route deliver remote packet', ping('a', '198.51.100.2').returncode == 0)
        neigh = json.loads(ni('a', '-j', 'neigh', 'show', 'dev', 'a0').stdout)
        check('off-link IPv4 uses gateway neighbour rather than remote-host ARP', any((n['dst'] == '192.0.2.1' and n.get('lladdr') == '02:00:00:00:00:01' for n in neigh)) and (not any((n['dst'] == '198.51.100.2' for n in neigh))))
        chosen = json.loads(ni('a', '-j', 'route', 'get', '198.51.100.2').stdout)[0]
        check('route lookup selects gateway interface and source', chosen['gateway'] == '192.0.2.1' and chosen['dev'] == 'a0' and (chosen['prefsrc'] == '192.0.2.2'))
        low = ping('a', '198.51.100.2', '-t', '1', ok=False)
        check('TTL one expires at forwarding router', low.returncode != 0 and 'Time to live exceeded' in low.stdout)
        with tempfile.TemporaryDirectory(prefix='link-capture-') as temp:
            capture = Path(temp) / 'forward.pcap'
            proc = subprocess.Popen(['ip', 'netns', 'exec', 'r', 'tcpdump', '-n', '-U', '-i', 'r1', '-c', '1', '-w', str(capture), 'icmp[icmptype] == icmp-echo'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                while True:
                    ready, _, _ = select.select([proc.stderr], [], [], 5)
                    if not ready:
                        raise AssertionError('capture not ready')
                    line = proc.stderr.readline()
                    if 'listening on' in line:
                        break
                    if proc.poll() is not None:
                        raise AssertionError(line)
                ping('a', '198.51.100.2', '-t', '8')
                proc.communicate(timeout=5)
                text = cmd('tcpdump', '-n', '-e', '-vv', '-r', str(capture)).stdout
                evidence['forwarded_packet'] = text.strip()
                check('router decrements IPv4 TTL and rewrites per-link MACs', all((s in text for s in ['ttl 7', '192.0.2.2 > 198.51.100.2', '02:00:00:00:01:01 > 02:00:00:00:01:02'])))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.communicate(timeout=5)
        ni('r', 'route', 'add', 'blackhole', '198.51.100.0/25')
        check('more-specific blackhole outranks connected broader route', ping('a', '198.51.100.2', ok=False).returncode != 0)
        ni('r', 'route', 'add', '198.51.100.2/32', 'dev', 'r1', 'metric', '999')
        check('still-more-specific host route wins despite larger metric', ping('a', '198.51.100.2').returncode == 0)
        ni('r', 'route', 'del', '198.51.100.2/32')
        ni('r', 'route', 'del', 'blackhole', '198.51.100.0/25')
        code = "import socket,json; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(5);s.bind(('198.51.100.2',0));print(json.dumps({'port':s.getsockname()[1]}),flush=True);data,peer=s.recvfrom(128);s.sendto(data,peer);print(json.dumps({'peer':peer[0],'data':data.decode()}),flush=True)"

        def exchange():
            receiver = subprocess.Popen(['ip', 'netns', 'exec', 'b', 'python', '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                port = json.loads(receiver.stdout.readline())['port']
                client = "import socket; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(3);s.sendto(b'fixture',('198.51.100.2'," + str(port) + "));assert s.recvfrom(128)[0]==b'fixture'"
                ns('a', 'python', '-c', client)
                out, err = receiver.communicate(timeout=5)
                assert receiver.returncode == 0, err
                return json.loads(out)['peer']
            finally:
                if receiver.poll() is None:
                    receiver.terminate()
                    receiver.communicate(timeout=5)
        evidence['routed_udp_source'] = exchange()
        check('ordinary routed UDP preserves source IP', evidence['routed_udp_source'] == '192.0.2.2')
        ns('r', 'iptables', '-t', 'nat', '-A', 'POSTROUTING', '-s', '192.0.2.0/24', '-d', '198.51.100.0/24', '-o', 'r1', '-j', 'MASQUERADE')
        evidence['translated_udp_source'] = exchange()
        check('configured source NAT changes remote observed source', evidence['translated_udp_source'] == '198.51.100.1')
        ns('r', 'iptables', '-t', 'nat', '-F', 'POSTROUTING')
        for name, iface, addr in [('a', 'a0', '2001:db8:10::2/64'), ('p', 'p0', '2001:db8:10::3/64'), ('r', 'r0', '2001:db8:10::1/64'), ('r', 'r1', '2001:db8:20::1/64'), ('b', 'b0', '2001:db8:20::2/64')]:
            ni(name, '-6', 'addr', 'add', addr, 'dev', iface, 'nodad')
        check('IPv6 same-link peer communication works without ARP', ping('a', '2001:db8:10::3', '-6').returncode == 0)
        nd = json.loads(ni('a', '-6', '-j', 'neigh', 'show', 'dev', 'a0').stdout)
        check('IPv6 neighbour table maps peer through NDP', any((e['dst'] == '2001:db8:10::3' and e.get('lladdr') == '02:00:00:00:00:03' for e in nd)))
        ni('a', '-6', 'route', 'add', 'default', 'via', '2001:db8:10::1')
        ni('b', '-6', 'route', 'add', 'default', 'via', '2001:db8:20::1')
        forward('r', 'net.ipv6.conf.all.forwarding', 1)
        check('configured IPv6 forwarding delivers between prefixes', ping('a', '2001:db8:20::2', '-6').returncode == 0)
        ni('r', 'link', 'set', 'r1', 'mtu', '1280')
        ni('b', 'link', 'set', 'b0', 'mtu', '1280')
        too_big = ping('a', '198.51.100.2', '-M', 'do', '-s', '1400', ok=False)
        evidence['ipv4_pmtu'] = too_big.stdout + too_big.stderr
        check('IPv4 DF traffic reports smaller outgoing MTU', too_big.returncode != 0 and ('mtu = 1280' in too_big.stdout or 'mtu=1280' in too_big.stderr or 'mtu=1280' in too_big.stdout))
        check('IPv4 fragmentation permitted can deliver larger payload', ping('a', '198.51.100.2', '-M', 'dont', '-s', '1400').returncode == 0)
        too_big6 = ping('a', '2001:db8:20::2', '-6', '-M', 'do', '-s', '1400', ok=False)
        evidence['ipv6_pmtu'] = too_big6.stdout + too_big6.stderr
        check('IPv6 reports Packet Too Big instead of router fragmentation', too_big6.returncode != 0 and ('Packet too big' in too_big6.stdout or 'mtu=1280' in too_big6.stderr))
        return {'checks': len(passed), 'passed': passed, 'observations': evidence, 'kernel': platform.release(), 'python': sys.version, 'iproute2': ip('-Version').stdout.strip(), 'iptables': cmd('iptables', '--version').stdout.strip(), 'tcpdump': cmd('tcpdump', '--version').stdout.splitlines()[0], 'scope': 'Actual owned privileged container/isolated VM;Linuxbridge VLAN10/20,veth namespaces,IPv4/IPv6 forwarding,ARP/NDP,route lookup/LPM,NAT,TTL/MAC capture and1280MTU. IPv6 fixture uses nodad;no DAD/RA/SLAAC experiment. No physical cable,radio,STP convergence,hardware ASIC,BGP/OSPF,RPKI,Internet/cloud path,security isolation or performance certification.'}
    finally:
        for name in reversed(owned):
            ip('netns', 'del', name, ok=False)
        ip('link', 'del', 'br0', ok=False)
if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
