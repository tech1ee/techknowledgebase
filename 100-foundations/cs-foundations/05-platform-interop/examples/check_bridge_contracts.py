"""Actual installed CFFI generation, native execution and compiler refusal."""
from pathlib import Path
import hashlib,json,platform,subprocess,sys,tempfile
import cffi
HERE=Path(__file__).resolve().parent
names=['bridge_api.h','bridge_api.c','build_bridge.py','bridge_adapter.py','bridge_client.py','check_bridge_contracts.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(args):return subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=120,cwd=HERE)
assert platform.system()=='Darwin'and platform.machine()=='arm64'
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':sha(HERE/n)}for n in names]
result={'versions':{'Python':platform.python_version(),'cffi':cffi.__version__},'compile_inputs':inputs}
with tempfile.TemporaryDirectory(prefix='tech-bindings-')as td:
 d=Path(td)
 good=invoke([sys.executable,HERE/'build_bridge.py',d/'good']);assert good.returncode==0,good.stderr
 result['build']=json.loads((d/'good/build-evidence.json').read_text());result['build_diagnostics']={'stdout':good.stdout,'stderr':good.stderr}
 child=invoke([sys.executable,HERE/'bridge_client.py',d/'good']);assert child.returncode==0 and not child.stderr,{'out':child.stdout,'error':child.stderr}
 result['native']=json.loads(child.stdout)
 bad=invoke([sys.executable,HERE/'build_bridge.py',d/'bad','--bad-declaration'])
 assert bad.returncode!=0 and 'too many arguments to function call'in bad.stderr,bad.stderr
 result['compiler_refusal']={'exit':bad.returncode,'diagnostic':'too many arguments to function call','reason':'CFFI declaration supplies four native arguments, real included header declares three. Generated C compile rejects this mismatch. Not every semantic/type mismatch is guaranteed detectable.','diagnostic_excerpt':'\n'.join(line for line in bad.stderr.splitlines()if 'error:'in line or 'too many arguments'in line)[:2000]}
 result['cleanup']='Owned generator/build/compiler/client children completed; generated C, extension modules, native objects and bad-build artifacts removed after child unload/exit. No package install, shared service or global configuration change.'
assert all(sha(HERE/n)==x['sha256']for n,x in zip(names,inputs))
print(json.dumps(result,indent=2))
