"""Observe target layouts and cross-check an explicit protocol, not raw structs."""
from pathlib import Path
import ctypes as C,hashlib,json,platform,subprocess,sys,tempfile,unittest
from layout_codec import Packet,encode,decode
HERE=Path(__file__).resolve().parent
names=['layout_codec.py','test_layout_codec.py','layout_contract.h','layout_contract.c','layout_native.c','LayoutObservation.swift','check_layout_contracts.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
    assert p.returncode==0,{'args':list(map(str,args)),'stdout':p.stdout,'stderr':p.stderr}
    assert not p.stderr,p.stderr
    return p.stdout
assert platform.system()=='Darwin' and platform.machine()=='arm64'
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':sha(HERE/n)}for n in names]
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_layout_codec.py')
with open('/dev/null','w')as stream:result=unittest.TextTestRunner(stream=stream).run(suite)
assert result.wasSuccessful()
sdk=run(['xcrun','--show-sdk-path']).strip();clang=run(['xcrun','--find','clang']).strip();swift=run(['xcrun','--find','swiftc']).strip()
sv=subprocess.run([swift,'--version'],capture_output=True,text=True,check=True)
x={'versions':{'Python':platform.python_version(),'clang':run([clang,'--version']).splitlines()[0],'Swift':sv.stdout.strip(),'Swift_driver':sv.stderr.strip()},'standard_library_cases':result.testsRun,'compile_inputs':inputs}
with tempfile.TemporaryDirectory(prefix='tech-layout-')as td:
    d=Path(td);base=[clang,'-isysroot',sdk,'-std=c17','-Wall','-Wextra','-Werror','-O2','-fno-lto']
    run([*base,'-fsanitize=undefined',HERE/'layout_contract.c',HERE/'layout_native.c','-o',d/'native'])
    x['C_native']=json.loads(run([d/'native']))
    run([swift,'-sdk',sdk,'-swift-version','6','-warnings-as-errors','-O',HERE/'LayoutObservation.swift','-o',d/'swift'])
    x['Swift_native']=json.loads(run([d/'swift']))
    run([*base,'-dynamiclib',HERE/'layout_contract.c','-o',d/'liblayout.dylib'])
    # Library mapping lives only in this owned child; parent can remove it after exit.
    child='''import ctypes as C,json,sys
from layout_codec import Packet,encode,decode
class Native(C.Structure):_fields_=[('version',C.c_uint8),('count',C.c_uint32),('flags',C.c_uint16)]
lib=C.CDLL(sys.argv[1]);U=C.POINTER(C.c_uint8)
lib.layout_size.restype=C.c_size_t;lib.layout_align.restype=C.c_size_t;lib.layout_count_offset.restype=C.c_size_t
assert lib.layout_size()==C.sizeof(Native)==12
assert lib.layout_align()==C.alignment(Native)==4
assert lib.layout_count_offset()==Native.count.offset==4
lib.layout_encode.argtypes=[C.POINTER(Native),U,C.c_size_t];lib.layout_encode.restype=C.c_int
lib.layout_decode.argtypes=[U,C.c_size_t,C.POINTER(Native)];lib.layout_decode.restype=C.c_int
cases=[]
for count,flags in [(0,0),(42,3),(1000,3)]:
 p=Packet(count,flags);n=Native(1,count,flags);out=(C.c_uint8*7)()
 assert lib.layout_encode(C.byref(n),out,7)==0
 assert bytes(out)==encode(p) and decode(bytes(out))==p
 source=(C.c_uint8*7).from_buffer_copy(encode(p));actual=Native()
 assert lib.layout_decode(source,7,C.byref(actual))==0
 assert (actual.version,actual.count,actual.flags)==(1,count,flags)
 cases.append({'count':count,'flags':flags})
print(json.dumps({'layout_conditions':3,'cross_language_packets':cases,'conditions_per_packet':4,'scope':'Three packets each encode status/semanticwire and decode status/semanticfields; no repeat counted as new stdlib case.'}))
'''
    (d/'child.py').write_text(child)
    # Use -c with explicitly scoped import path; no global Python configuration.
    x['cross_language']=json.loads(run([sys.executable,'-c','import sys;sys.path.insert(0,'+repr(str(HERE))+');'+child,d/'liblayout.dylib']))
assert all(sha(HERE/n)==a['sha256']for n,a in zip(names,inputs))
x['cleanup']='Owned native/Swift/Python children complete; temporary UBSan executable, shared library, source and Swift executable removed. No packed field pointer is dereferenced, no padding sent as protocol.'
print(json.dumps(x,indent=2))
