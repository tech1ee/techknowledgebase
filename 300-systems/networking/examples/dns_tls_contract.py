"""Private synthetic DNS UDP/TCP/DoT and explicit-key DNSSEC validation."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import ipaddress
import json
from pathlib import Path
import socket
import socketserver
import ssl
import struct
import tempfile
import threading
import time
import dns.dnssec
import dns.exception
import dns.flags
import dns.message
import dns.name
import dns.query
import dns.rcode
import dns.rdatatype
import dns.resolver
import dns.rrset
import dns.version
import cryptography
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

def read_exact(sock, count):
    parts = []
    while count:
        data = sock.recv(count)
        if not data:
            raise EOFError('incomplete DNS TCP frame')
        parts.append(data)
        count -= len(data)
    return b''.join(parts)

@contextmanager
def fixture(tls_context=None):
    counts = {}
    lock = threading.Lock()

    def response(wire, tcp):
        query = dns.message.from_wire(wire)
        question = query.question[0]
        name = question.name.to_text()
        with lock:
            counts[name] = counts.get(name, 0) + 1
        result = dns.message.make_response(query)
        result.flags |= dns.flags.AA
        soa = dns.rrset.from_text('lesson.test.', 60, 'IN', 'SOA', 'ns.lesson.test. hostmaster.lesson.test. 1 60 60 60 10')
        if not question.name.is_subdomain(dns.name.from_text('lesson.test.')):
            result.set_rcode(dns.rcode.REFUSED)
            result.flags &= ~dns.flags.AA
        elif name == 'missing.lesson.test.':
            result.set_rcode(dns.rcode.NXDOMAIN)
            result.authority.append(soa)
        elif name == 'empty.lesson.test.':
            result.authority.append(soa)
        elif name == 'large.lesson.test.' and (not tcp):
            result.flags |= dns.flags.TC
        elif name == 'wrongid.lesson.test.':
            result.id = (result.id + 1) % 65536
        elif name == 'alias.lesson.test.':
            result.answer.append(dns.rrset.from_text(name, 30, 'IN', 'CNAME', 'a.lesson.test.'))
            result.answer.append(dns.rrset.from_text('a.lesson.test.', 30, 'IN', 'A', '192.0.2.8'))
        elif name == 'ad.lesson.test.':
            result.flags |= dns.flags.AD
            result.answer.append(dns.rrset.from_text(name, 30, 'IN', 'A', '192.0.2.66'))
        elif question.rdtype == dns.rdatatype.AAAA:
            result.answer.append(dns.rrset.from_text(name, 30, 'IN', 'AAAA', '2001:db8::8'))
        else:
            result.answer.append(dns.rrset.from_text(name, 30, 'IN', 'A', '192.0.2.8'))
        return result.to_wire()

    class UDP(socketserver.BaseRequestHandler):

        def handle(self):
            wire, sock = self.request
            sock.sendto(response(wire, False), self.client_address)

    class TCP(socketserver.BaseRequestHandler):

        def handle(self):
            self.request.settimeout(3)
            size = struct.unpack('!H', read_exact(self.request, 2))[0]
            wire = response(read_exact(self.request, size), True)
            self.request.sendall(struct.pack('!H', len(wire)) + wire)

    class US(socketserver.ThreadingMixIn, socketserver.UDPServer):
        daemon_threads = False

    class TS(socketserver.ThreadingMixIn, socketserver.TCPServer):
        daemon_threads = False
    udp = US(('127.0.0.1', 0), UDP)
    try:
        tcp = TS(('127.0.0.1', udp.server_address[1]), TCP)
    except BaseException:
        udp.server_close()
        raise
    if tls_context:
        tcp.socket = tls_context.wrap_socket(tcp.socket, server_side=True)
    threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in [udp, tcp]]
    for thread in threads:
        thread.start()
    try:
        yield {'port': udp.server_address[1], 'counts': counts, 'lock': lock}
    finally:
        for server in [udp, tcp]:
            server.shutdown()
            server.server_close()
        for thread in threads:
            thread.join(5)
            assert not thread.is_alive()

def certificates(work):
    now = datetime.now(timezone.utc)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    leaf_key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Private DNS lesson CA')])
    ca = x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(ca_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(days=1)).add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).add_extension(x509.KeyUsage(False, False, False, False, False, True, True, None, None), critical=True).add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), False).sign(ca_key, hashes.SHA256())
    leaf = x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'dot.lesson.test')])).issuer_name(name).public_key(leaf_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(days=1)).add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True).add_extension(x509.KeyUsage(True, False, False, False, False, False, False, None, None), critical=True).add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False).add_extension(x509.SubjectAlternativeName([x509.DNSName('dot.lesson.test')]), False).add_extension(x509.SubjectKeyIdentifier.from_public_key(leaf_key.public_key()), False).add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), False).sign(ca_key, hashes.SHA256())
    (work / 'ca.pem').write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    (work / 'leaf.pem').write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    (work / 'leaf.key').write_bytes(leaf_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(work / 'leaf.pem', work / 'leaf.key')
    return (server, ssl.create_default_context(cafile=str(work / 'ca.pem')))

def run():
    passed = []

    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)
    with fixture() as f:

        def query(name, kind='A'):
            return dns.query.udp(dns.message.make_query(name, kind), '127.0.0.1', port=f['port'], timeout=2)
        check('fixture refuses questions outside its owned test zone', query('outside.invalid.').rcode() == dns.rcode.REFUSED)
        check('UDP DNS returns typed A RRset', query('a.lesson.test.').answer[0][0].address == '192.0.2.8')
        check('AAAA data remains an IPv6 RR type', query('a.lesson.test.', 'AAAA').answer[0][0].address == '2001:db8::8')
        alias = query('alias.lesson.test.')
        check('CNAME and terminal address are separate RRsets', alias.answer[0].rdtype == dns.rdatatype.CNAME and alias.answer[1].name == dns.name.from_text('a.lesson.test.'))
        missing = query('missing.lesson.test.')
        check('NXDOMAIN differs from successful empty answer', missing.rcode() == dns.rcode.NXDOMAIN and bool(missing.authority))
        empty = query('empty.lesson.test.', 'AAAA')
        check('NODATA is NOERROR with no requested answer RRset', empty.rcode() == dns.rcode.NOERROR and (not empty.answer) and bool(empty.authority))
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = ['127.0.0.1']
        resolver.port = f['port']
        resolver.timeout = 1
        resolver.lifetime = 2
        resolver.cache = dns.resolver.Cache()
        try:
            resolver.resolve('missing.lesson.test.', 'A', search=False)
        except dns.resolver.NXDOMAIN:
            check('resolver surfaces NXDOMAIN as a distinct result', True)
        else:
            raise AssertionError('missing NXDOMAIN')
        try:
            resolver.resolve('empty.lesson.test.', 'AAAA', search=False)
        except dns.resolver.NoAnswer:
            check('resolver distinguishes absent RR type from absent name', True)
        else:
            raise AssertionError('missing NoAnswer')
        negative = resolver.resolve('empty.lesson.test.', 'AAAA', search=False, raise_on_no_answer=False)
        check('negative cache expiry uses bounded SOA-derived lifetime', 8 < negative.expiration - time.time() <= 10)
        resolver.resolve('a.lesson.test.', 'A', search=False)
        with f['lock']:
            before = f['counts']['a.lesson.test.']
        resolver.resolve('a.lesson.test.', 'A', search=False)
        with f['lock']:
            after = f['counts']['a.lesson.test.']
        check('repeated resolver lookup can use cached answer', after == before)
        resolver.cache.flush()
        resolver.resolve('a.lesson.test.', 'A', search=False)
        with f['lock']:
            after = f['counts']['a.lesson.test.']
        check('explicit local cache flush causes fresh fixture query', after == before + 1)
        message, used_tcp = dns.query.udp_with_fallback(dns.message.make_query('large.lesson.test.', 'A'), '127.0.0.1', port=f['port'], timeout=2)
        check('UDP truncation triggers actual TCP fallback', used_tcp and bool(message.answer))
        try:
            query('wrongid.lesson.test.')
        except dns.query.BadResponse:
            check('transaction mismatch is refused by query client', True)
        else:
            raise AssertionError('wrong ID accepted')
        ad = query('ad.lesson.test.')
        check('raw AD flag alone does not perform cryptographic validation', bool(ad.flags & dns.flags.AD) and (not any((rr.rdtype == dns.rdatatype.RRSIG for rr in ad.answer))))
    now = int(time.time())
    zone = dns.name.from_text('lesson.test.')
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dnskey = dns.dnssec.make_dnskey(key.public_key(), 'RSASHA256')
    keys = dns.rrset.from_rdata(zone, 300, dnskey)
    rrset = dns.rrset.from_text('a.lesson.test.', 30, 'IN', 'A', '192.0.2.8')
    signature = dns.dnssec.sign(rrset, key, zone, dnskey, inception=now - 60, expiration=now + 3600)
    sigs = dns.rrset.from_rdata(rrset.name, 30, signature)
    dns.dnssec.validate(rrset, sigs, {zone: keys}, now=now)
    check('RRset signature validates under explicitly trusted fixture DNSKEY', True)
    tampered = dns.rrset.from_text('a.lesson.test.', 30, 'IN', 'A', '192.0.2.9')
    for label, data, keyset, moment in [('tampered RRset', tampered, keys, now), ('expired signature', rrset, keys, now + 7200), ('wrong key', rrset, dns.rrset.from_rdata(zone, 300, dns.dnssec.make_dnskey(rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key(), 'RSASHA256')), now)]:
        try:
            dns.dnssec.validate(data, sigs, {zone: keyset}, now=moment)
        except dns.dnssec.ValidationFailure:
            check('DNSSEC refuses ' + label, True)
        else:
            raise AssertionError(label + ' accepted')
    ds = dns.dnssec.make_ds(zone, dnskey, 'SHA256')
    check('DS binds key digest and algorithm rather than encrypting answer', ds.key_tag == dns.dnssec.key_id(dnskey) and ds.digest_type == 2)
    with tempfile.TemporaryDirectory(prefix='tech-dot-certs-') as temp:
        server, trusted = certificates(Path(temp))
        with fixture(server) as f:
            q = dns.message.make_query('a.lesson.test.', 'A')
            answer = dns.query.tls(q, '127.0.0.1', port=f['port'], timeout=2, ssl_context=trusted, server_hostname='dot.lesson.test')
            check('DoT exchanges framed DNS under explicit CA and service trust', answer.answer[0][0].address == '192.0.2.8' and (not answer.flags & dns.flags.AD))
            for label, context, name in [('wrong service name', trusted, 'wrong.lesson.test'), ('untrusted CA', ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), 'dot.lesson.test')]:
                try:
                    dns.query.tls(q, '127.0.0.1', port=f['port'], timeout=2, ssl_context=context, server_hostname=name)
                except ssl.SSLCertVerificationError:
                    check('DoT refuses ' + label, True)
                else:
                    raise AssertionError(label + ' accepted')
    return {'checks': len(passed), 'passed': passed, 'dnspython': dns.version.version, 'cryptography': cryptography.__version__, 'TLS': ssl.OPENSSL_VERSION, 'scope': 'Actual private IPv4 loopback DNS UDP/TCP/DoT and local DNSSEC cryptography for lesson.test. Explicit key trust,not Internet root-chain validation or complete DNSSEC resolver. Synthetic authoritative replies are learning fixtures,not production DNS. No system resolver,zone,trust-store,proxy,external DNS,DoH/DoQ/ECH/CT/CAA/OCSP or ACME operation.', 'cleanup': 'Listeners,request/server threads and temporary private CA/leaf files removed;DNSSEC signing keys existed only in process memory.'}
if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
