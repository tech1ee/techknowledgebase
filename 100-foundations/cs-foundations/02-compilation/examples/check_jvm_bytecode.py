"""Own Java17 class-file/artifact/verification experiment; no JVM service changes."""
from pathlib import Path
import json
import platform
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=30)


def code_stack_offset(data, method_name):
    """Read this actual javac class layout, locating a named Code.max_stack field.

    A bounded fixture parser, not a general class-file validator or security parser.
    """
    pos=8
    def u2():
        nonlocal pos
        value=struct.unpack_from('>H',data,pos)[0];pos+=2;return value
    def u4():
        nonlocal pos
        value=struct.unpack_from('>I',data,pos)[0];pos+=4;return value
    pool={};count=u2();index=1
    while index<count:
        tag=data[pos];pos+=1
        if tag==1:
            length=u2();pool[index]=data[pos:pos+length].decode('utf-8');pos+=length
        elif tag in (3,4):pos+=4
        elif tag in (5,6):pos+=8;index+=1
        elif tag in (7,8,16,19,20):pos+=2
        elif tag in (9,10,11,12,17,18):pos+=4
        elif tag==15:pos+=3
        else:raise AssertionError(f'unexpected constant tag {tag}')
        index+=1
    pos+=6
    interfaces=u2();pos+=2*interfaces
    def attributes(capture=False):
        nonlocal pos
        result=None
        for _ in range(u2()):
            name=pool.get(u2());length=u4()
            if capture and name=='Code':result=pos
            pos+=length
        return result
    for _ in range(u2()):
        pos+=6;attributes()
    for _ in range(u2()):
        u2();name=pool.get(u2());u2()
        found=attributes(name==method_name)
        if found is not None:return found
    raise AssertionError('named method Code attribute not found')


def main():
    java,javac,javap=(shutil.which(x)for x in ('java','javac','javap'))
    assert all((java,javac,javap)), 'installed JDK tools required'
    versions={}
    for name,path in [('java',java),('javac',javac),('javap',javap)]:
        result=run([path,'-version']);result.check_returncode();versions[name]=result.stdout+result.stderr
    conditions=[]
    def verify(value,label):
        assert value,label
        conditions.append(label)
    with tempfile.TemporaryDirectory(prefix='tech-bytecode-') as directory:
        temp=Path(directory)
        result=run([javac,'--release','17','-Xlint:all','-Werror','-d',str(temp),str(HERE/'BytecodeSubject.java'),str(HERE/'BytecodeLab.java')]);result.check_returncode()
        subject=temp/'BytecodeSubject.class';data=subject.read_bytes()
        verify(data[:4]==bytes.fromhex('cafebabe'),'class magic is CAFEBABE')
        verify(struct.unpack_from('>H',data,6)[0]==61,'--release17 emits major version61')
        dump=run([javap,'-classpath',str(temp),'-c','-v','BytecodeSubject']);dump.check_returncode()
        verify('imul' in dump.stdout and 'iadd' in dump.stdout,'parameter expression retains multiply and add bytecodes')
        verify('invokedynamic' in dump.stdout and 'StringConcatFactory' in dump.stdout,'actual javac17 string concat uses invokedynamic bootstrap')
        verify('bipush        14' in dump.stdout,'constant expression already emitted as integer14')
        verify('StackMapTable' in dump.stdout,'branch method has stack map metadata')
        flags=[java,'-Xverify:all','-Xint','-cp',str(temp),'BytecodeLab']
        observed=run(flags+[str(subject)]);observed.check_returncode();valid=json.loads(observed.stdout)
        verify(valid['checks']==16,'sixteen Java runtime/loader/initialization assertions passed')
        offset=code_stack_offset(data,'score')
        verify(struct.unpack_from('>H',data,offset)[0]>=3,'score max_stack accommodates three loaded integers')
        broken=bytearray(data);struct.pack_into('>H',broken,offset,0)
        stack_file=temp/'invalid-stack.class';stack_file.write_bytes(broken)
        failures={}
        for label,bytes_value,error_type in [('stack',bytes(broken),'VerifyError'),('magic',b'\x00\x00\x00\x00'+data[4:],'ClassFormatError')]:
            path=temp/f'invalid-{label}.class';path.write_bytes(bytes_value)
            result=run(flags+['load',str(path)])
            verify(result.returncode!=0 and error_type in result.stderr, f'isolated {label} corruption refused with {error_type}')
            failures[label]={'exit_code':result.returncode,'expected':error_type,'stderr':result.stderr}
        report={'platform':platform.platform(),'tools':versions,'runner_conditions':len(conditions),'assertions':conditions,'Java_runtime_assertions':valid,'expected_corrupt_class_refusals':failures,'javap_output':dump.stdout,
                'scope':'Actual --release17 class emission and Java17 interpreted/full-verification execution, including load-without-init, one initialization, same-name/different-defining-loader class identity, checked bounds/division, wrapped int addition. Native/DEX/ART/Wasm/JIT performance not executed. Corrupt class cases only owned children, not a verifier completeness or hostile-code sandbox proof.'}
    report['cleanup']='All owned javac/javap/JVM children exited, temporary classes and corrupt copies removed. No package download, shared JVM/VM/service, global flags or SecurityManager configuration changed.'
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
