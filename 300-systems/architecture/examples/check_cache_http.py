"""Reproduce real browser cache checks in one owned named CLI session and server."""
import argparse,json,select,subprocess,uuid
from pathlib import Path

def main(cli,node):
    directory=Path(__file__).resolve().parent;session='cache-http-'+uuid.uuid4().hex[:10]
    server=subprocess.Popen([node,str(directory/'cache_http_fixture.mjs')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    opened=False
    def command(*args):
        result=subprocess.run([cli,'-s='+session,*args],capture_output=True,text=True,timeout=60)
        if result.returncode or '### Error' in result.stdout:raise RuntimeError(result.stdout+'\n'+result.stderr)
        return result.stdout
    try:
        if not select.select([server.stdout],[],[],10)[0]:raise TimeoutError('owned HTTP fixture startup')
        line=server.stdout.readline()
        if not line:raise RuntimeError(server.stderr.read())
        address=json.loads(line);opened=True;command('open',address['base'])
        output=command('run-code',(directory/'cache_http_check.js').read_text())
        result=json.loads(output.split('### Result\n',1)[1].split('\n### ',1)[0])
        version_output=command('run-code','async page => page.context().browser().version()')
        result['browser_version']=json.loads(version_output.split('### Result\n',1)[1].split('\n### ',1)[0])
        result['node_version']=subprocess.check_output([node,'--version'],text=True).strip()
        print(json.dumps(result,indent=2))
    finally:
        if opened:
            try:command('close')
            except Exception:pass
        if server.poll() is None:server.terminate()
        try:server.wait(timeout=5)
        except subprocess.TimeoutExpired:server.kill();server.wait()
        server.stdout.close();server.stderr.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--playwright-cli',required=True);p.add_argument('--node',default='node');a=p.parse_args();main(a.playwright_cli,a.node)
