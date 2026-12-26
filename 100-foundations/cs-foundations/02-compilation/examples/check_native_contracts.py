"""Owned C/LLVM target, ABI, LTO and instrumented-AOT profile experiment on macOS."""
from pathlib import Path
import ctypes
import json
import os
import platform
import subprocess
import struct
import tempfile

HERE=Path(__file__).resolve().parent

def run(args,**kwargs):
    return subprocess.run(args,capture_output=True,text=True,timeout=60,**kwargs)


def main():
    clang=run(['xcrun','--find','clang']);clang.check_returncode();compiler=clang.stdout.strip()
    sdk=run(['xcrun','--sdk','macosx','--show-sdk-path']);sdk.check_returncode()
    version=run([compiler,'--version']);version.check_returncode()
    base=[compiler,'-isysroot',sdk.stdout.strip(),'-std=c11','-Wall','-Wextra','-Werror']
    conditions=[]
    def verify(value,label):
        assert value,label
        conditions.append(label)
    with tempfile.TemporaryDirectory(prefix='tech-native-contracts-') as folder:
        temp=Path(folder);targets={}
        tiny=temp/'tiny.c';tiny.write_text('int add(int a, int b) { return a + b; }\n')
        for arch in ('arm64','x86_64'):
            obj=temp/(arch+'.o')
            result=run(base+['-target',arch+'-apple-macos26.0','-c',str(tiny),'-o',str(obj)]);result.check_returncode()
            description=run(['file',str(obj)]);description.check_returncode();targets[arch]=description.stdout
            verify('Mach-O 64-bit object' in description.stdout and arch in description.stdout,
                   f'actual {arch} object emitted and inspected without executing foreign target')
        bitcode=temp/'score.bc'
        result=run(base+['-O2','-emit-llvm','-c',str(HERE/'score.c'),'-o',str(bitcode)]);result.check_returncode()
        data=bitcode.read_bytes()
        if data[:4]==bytes.fromhex('dec0170b'):
            magic,wrapper_version,offset,size,cpu=struct.unpack_from('<IIIII',data)
            verify(offset>=20 and offset+size<=len(data),'Darwin bitcode wrapper has in-range payload')
            payload=data[offset:offset+size]
            container={'kind':'Darwin wrapper','version':wrapper_version,'offset':offset,'payload_bytes':size,'cpu_type':cpu}
        else:
            payload=data;container={'kind':'raw bitcode'}
        verify(payload[:4]==b'BC\xc0\xde','actual LLVM bitcode payload has raw BC magic')
        expected='-3:-2\n0:7\n5:22\nconstant:14\n'
        outputs={}
        for label,arguments in [('bitcode',[str(bitcode),str(HERE/'score_main.c')]),
                                ('ordinary',[str(HERE/'score.c'),str(HERE/'score_main.c')]),
                                ('LTO',['-flto',str(HERE/'score.c'),str(HERE/'score_main.c')])]:
            binary=temp/label
            result=run(base+['-O2',*arguments,'-o',str(binary)]);result.check_returncode()
            result=run([str(binary)]);result.check_returncode();outputs[label]=result.stdout
            verify(result.stdout==expected,f'{label} build preserves bounded observable outputs')
        instrumented=temp/'instrumented';raw=temp/'owned.profraw';profile=temp/'owned.profdata';guided=temp/'guided'
        sources=[str(HERE/'score.c'),str(HERE/'score_main.c')]
        result=run(base+['-O2','-fprofile-instr-generate',*sources,'-o',str(instrumented)]);result.check_returncode()
        environment=dict(os.environ);environment['LLVM_PROFILE_FILE']=str(raw)
        result=run([str(instrumented)],env=environment);result.check_returncode()
        verify(result.stdout==expected and raw.stat().st_size>0,'owned instrumented AOT run produces scoped profile data')
        result=run(['xcrun','llvm-profdata','merge','-o',str(profile),str(raw)]);result.check_returncode()
        verify(profile.stat().st_size>0,'profile merged for subsequent AOT compilation')
        result=run(base+['-O2','-fprofile-instr-use='+str(profile),*sources,'-o',str(guided)]);result.check_returncode()
        result=run([str(guided)]);result.check_returncode()
        verify(result.stdout==expected,'profile-guided AOT build executes expected bounded results')
        profiled_ir=temp/'profiled.ll'
        result=run(base+['-O2','-fprofile-instr-use='+str(profile),'-S','-emit-llvm',str(HERE/'score.c'),'-o',str(profiled_ir)]);result.check_returncode()
        verify('function_entry_count' in profiled_ir.read_text() and '!prof' in profiled_ir.read_text(),'profile-use LLVM artifact contains function entry count metadata')
        library=temp/'libtechrecord.dylib'
        result=run(base+['-O2','-dynamiclib',str(HERE/'abi_record.c'),'-o',str(library)]);result.check_returncode()
        # Own child uses ctypes so the dynamic library is unloaded when that child exits.
        script=r'''
import ctypes,json,sys
class Record(ctypes.Structure):
    _fields_=[('kind',ctypes.c_uint32),('value',ctypes.c_double),('count',ctypes.c_size_t)]
lib=ctypes.CDLL(sys.argv[1]);checks=[]
def check(ok,label):
    assert ok,label
    checks.append(label)
for name in ['tech_record_size','tech_record_alignment','tech_record_value_offset','tech_record_count_offset']:
    function=getattr(lib,name);function.argtypes=[];function.restype=ctypes.c_size_t
check(ctypes.sizeof(Record)==lib.tech_record_size(),'structure size matches actual C layout')
check(ctypes.alignment(Record)==lib.tech_record_alignment(),'structure alignment matches C')
check(Record.value.offset==lib.tech_record_value_offset(),'double field offset matches C')
check(Record.count.offset==lib.tech_record_count_offset(),'size_t field offset matches C')
lib.tech_transform.argtypes=[ctypes.POINTER(Record),ctypes.POINTER(Record)];lib.tech_transform.restype=ctypes.c_int
source=Record(7,2.5,4);output=Record()
check(lib.tech_transform(ctypes.byref(source),ctypes.byref(output))==0,'declared pointer call succeeds')
check((output.kind,output.value,output.count)==(7,5.0,5),'native output fields have expected values')
check((source.kind,source.value,source.count)==(7,2.5,4),'borrowed input remains unchanged')
check(lib.tech_transform(None,ctypes.byref(output))==-1,'null input refused without dereference')
check((output.kind,output.value,output.count)==(7,5.0,5),'refused null input leaves output unchanged')
check(lib.tech_transform(ctypes.byref(source),None)==-1,'null output refused without dereference')
print(json.dumps({'checks':len(checks),'assertions':checks,'layout':{'size':ctypes.sizeof(Record),'alignment':ctypes.alignment(Record),'value_offset':Record.value.offset,'count_offset':Record.count.offset,'size_t':ctypes.sizeof(ctypes.c_size_t)}}))
'''
        result=run(['python3','-c',script,str(library)]);result.check_returncode();ffi=json.loads(result.stdout)
        verify(ffi['checks']==10,'owned FFI child completes ten actual ABI/pointer assertions')
        report={'platform':platform.platform(),'compiler':version.stdout,'runner_conditions':len(conditions),'assertions':conditions,'targets':targets,'bitcode_container':container,'execution_output':expected,'FFI_child':ffi,'scope':'Actual AppleClang21 cross-target objects only; host-native bitcode roundtrip/LTO/profile-guided AOT and C/Python ctypes ABI. Bounded values, no speed/size/portability/universal layout or target deployment guarantee. No KotlinNative build, Apple signing/export/device/Swift bridge execution.'}
    report['cleanup']='All own compiler/profiling/program/FFI children exited; child library mapping released, temporary objects/IR/profile/executables/library removed. LLVM_PROFILE_FILE scoped only to owned child. No package install, global compiler settings or shared VM/service changed.'
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
