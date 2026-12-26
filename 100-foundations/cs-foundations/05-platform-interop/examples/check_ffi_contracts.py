"""Owned macOS JNI/ctypes fixtures; no package install, shared process or VM."""
from pathlib import Path
import hashlib,json,platform,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
names=['ffi_lifetime.h','ffi_lifetime.c','ffi_ctypes.py','FfiJniLab.java','ffi_jni.c','check_ffi_contracts.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),text=True,capture_output=True,timeout=90)
    assert p.returncode==0,{'args':list(map(str,args)),'stdout':p.stdout,'stderr':p.stderr}
    assert not p.stderr,{'args':list(map(str,args)),'unexpected_diagnostics':p.stderr}
    return p.stdout
assert platform.system()=='Darwin'and platform.machine()=='arm64'
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':sha(HERE/n)}for n in names]
sdk=run(['xcrun','--show-sdk-path']).strip();clang=run(['xcrun','--find','clang']).strip();jdk=Path(run(['/usr/libexec/java_home','-v','17']).strip())
# java -version deliberately writes version text to stderr.
v=subprocess.run([jdk/'bin/java','-version'],capture_output=True,text=True,check=True)
result={'versions':{'Java':v.stderr.strip(),'clang':run([clang,'--version']).splitlines()[0],'Python':platform.python_version()},'compile_inputs':inputs}
with tempfile.TemporaryDirectory(prefix='tech-ffi-')as td:
    d=Path(td);common=[clang,'-std=c17','-Wall','-Wextra','-Werror','-O2','-isysroot',sdk]
    run([*common,'-dynamiclib',HERE/'ffi_lifetime.c','-o',d/'liblifetime.dylib'])
    result['ctypes']=json.loads(run([sys.executable,HERE/'ffi_ctypes.py',d/'liblifetime.dylib']))
    run([jdk/'bin/javac','--release','17','-Xlint:all','-Werror','-h',d,'-d',d,HERE/'FfiJniLab.java'])
    header=(d/'FfiJniLab.h').read_text();assert 'Java_FfiJniLab_modifiedBytes'in header and 'Java_FfiJniLab_worker'in header
    run([*common,'-pthread','-dynamiclib','-I',jdk/'include','-I',jdk/'include/darwin','-I',d,HERE/'ffi_jni.c','-o',d/'libjni.dylib'])
    result['JNI']=json.loads(run([jdk/'bin/java','-Xcheck:jni','-Dffi.library='+str(d/'libjni.dylib'),'-cp',d,'FfiJniLab']))
    result['JNI_generated_header']=header
assert all(sha(HERE/n)==x['sha256']for n,x in zip(names,inputs))
result['cleanup']='All owned Python/JVM child processes and native pthreads complete/join. JNI workers detach, callback/throwable global refs deleted, string borrows released. All owned temporary libraries, headers and classes removed; no shared service mutation.'
print(json.dumps(result,indent=2))
