"""Actual mutual TLS, explicit trust and URI-SAN application policy, owned loopback.

OpenSSL generates disposable CAs and leaves; no platform keychain or service used.
"""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import http.client
import json
from pathlib import Path
import shutil
import ssl
import subprocess
import tempfile
import threading


def main():
    openssl=shutil.which('openssl')
    if not openssl:raise RuntimeError('openssl executable required')
    passed=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        passed.append(name);print('PASS',name)
    with tempfile.TemporaryDirectory(prefix='tech-workload-mtls-') as folder:
        root=Path(folder)
        def run(*args):subprocess.run([openssl,*args],check=True,capture_output=True,text=True)
        def ca(name):
            run('req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(root/(name+'.key')),'-out',str(root/(name+'.pem')),'-days','1','-subj','/CN='+name,'-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign','-addext','subjectKeyIdentifier=hash')
        ca('trusted');ca('other')
        def leaf(name,authority,usage,san):
            run('req','-new','-newkey','rsa:2048','-nodes','-keyout',str(root/(name+'.key')),'-out',str(root/(name+'.csr')),'-subj','/CN='+name)
            ext=root/(name+'.ext');ext.write_text('basicConstraints=critical,CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage='+usage+'\nsubjectAltName='+san+'\n')
            run('x509','-req','-in',str(root/(name+'.csr')),'-CA',str(root/(authority+'.pem')),'-CAkey',str(root/(authority+'.key')),'-CAcreateserial','-out',str(root/(name+'.pem')),'-days','1','-extfile',str(ext))
        leaf('server','trusted','serverAuth','IP:127.0.0.1,DNS:localhost')
        leaf('wrong-name','trusted','serverAuth','DNS:other.invalid')
        principal='spiffe://lab.test/sa/catalog'
        leaf('catalog','trusted','clientAuth','URI:'+principal)
        leaf('rotated','trusted','clientAuth','URI:'+principal)
        leaf('reporter','trusted','clientAuth','URI:spiffe://lab.test/sa/reporter')
        leaf('untrusted','other','clientAuth','URI:'+principal)
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                cert=self.connection.getpeercert();ids=[value for kind,value in cert.get('subjectAltName',()) if kind=='URI']
                allowed=ids==[principal] and self.path=='/read'
                self.send_response(200 if allowed else 403);self.send_header('Content-Type','application/json');self.end_headers()
                self.wfile.write(json.dumps({'principal':ids[0] if len(ids)==1 else None,'serial':cert.get('serialNumber'),'allowed':allowed}).encode())
        servers=[];threads=[]
        def start(cert):
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(root/(cert+'.pem'),root/(cert+'.key'));ctx.load_verify_locations(root/'trusted.pem');ctx.verify_mode=ssl.CERT_REQUIRED
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();servers.append(server);threads.append(thread);return server.server_port
        port=start('server');bad_name_port=start('wrong-name')
        def request(client='catalog',trust='trusted',path='/read',target=port,headers=None):
            ctx=ssl.create_default_context(cafile=str(root/(trust+'.pem')))
            if client:ctx.load_cert_chain(root/(client+'.pem'),root/(client+'.key'))
            connection=http.client.HTTPSConnection('127.0.0.1',target,context=ctx,timeout=3)
            try:
                connection.request('GET',path,headers=headers or {});response=connection.getresponse();return response.status,json.loads(response.read())
            finally:connection.close()
        try:
            status,body=request();check('explicit CA trust and client certificate establish permitted workload',status==200 and body['principal']==principal)
            check('authenticated workload still cannot access another operation',request(path='/admin')[0]==403)
            check('trusted but unauthorized workload is refused by application policy',request(client='reporter')[0]==403)
            check('caller identity header cannot override verified certificate identity',request(client='reporter',headers={'X-Workload-Identity':principal})[0]==403)
            for name,kwargs,kind in [
                ('missing client certificate rejected',{'client':None},ssl.SSLError),
                ('untrusted client certificate rejected',{'client':'untrusted'},ssl.SSLError),
                ('client refuses an untrusted server chain',{'trust':'other'},ssl.SSLCertVerificationError),
                ('client verifies server endpoint name',{'target':bad_name_port},ssl.SSLCertVerificationError)]:
                try:request(**kwargs)
                except kind:check(name,True)
                else:raise AssertionError(name)
            status,new=request(client='rotated');check('new key and certificate preserve mapped workload identity',status==200 and new['principal']==principal and new['serial']!=body['serial'])
        finally:
            for server in servers:server.shutdown();server.server_close()
            for thread in threads:thread.join(timeout=3)
    print(json.dumps({'checks':len(passed),'passed':passed,'TLS':ssl.OPENSSL_VERSION,'scope':'Owned ephemeral CA/leaf keys, actual loopback mutual TLS and URI-SAN allowlist; trust/name checks enabled. No SPIRE, mesh, hot reload, revocation protocol, expiry injection or production PKI. Servers stopped and temporary private files removed.'},indent=2))


if __name__=='__main__':main()
