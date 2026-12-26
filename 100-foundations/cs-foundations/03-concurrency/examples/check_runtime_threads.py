"""Runtime context and explicit process-sharing evidence using owned resources."""
from pathlib import Path
import hashlib
import json
import os
from multiprocessing.shared_memory import SharedMemory
import platform
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from check_kotlin_concurrency import jar

HERE=Path(__file__).resolve().parent

def run(args,**kwargs):return subprocess.run(args,capture_output=True,text=True,timeout=45,**kwargs)


def main():
    version='2.4.21';compiler=jar('org.jetbrains.kotlin','kotlin-compiler-embeddable',version)
    poms=list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-'+version+'.pom'));assert len(poms)==1
    pom=ET.parse(poms[0]).getroot();ns={'m':'http://maven.apache.org/POM/4.0.0'}
    dependencies=[jar(*(d.find('m:'+field,ns).text for field in ('groupId','artifactId','version')))for d in pom.findall('m:dependencies/m:dependency',ns)]
    annotations=jar('org.jetbrains','annotations','13.0');stdlib=jar('org.jetbrains.kotlin','kotlin-stdlib',version)
    coroutines=jar('org.jetbrains.kotlinx','kotlinx-coroutines-core-jvm','1.11.0')
    jars=[compiler,*dependencies,annotations,stdlib,coroutines]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in set(jars)}
    tool=['java','-cp',os.pathsep.join(map(str,[compiler,*dependencies,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
    info=run(tool+['-version','-no-stdlib','-no-reflect']);info.check_returncode()
    with tempfile.TemporaryDirectory(prefix='tech-runtime-threads-') as folder:
        output=Path(folder)/'contracts.jar';classpath=os.pathsep.join(map(str,[stdlib,coroutines,annotations]))
        compiled=run(tool+['-no-stdlib','-no-reflect','-Werror','-jvm-target','17','-classpath',classpath,str(HERE/'RuntimeThreadsContracts.kt'),'-d',str(output)]);compiled.check_returncode()
        p=run(['java','-cp',os.pathsep.join([str(output),classpath]),'RuntimeThreadsContractsKt']);p.check_returncode();kotlin=json.loads(p.stdout)
        assert kotlin['checks']==20
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in set(jars)}
    labels=[]
    def verify(value,label):
        assert value,label
        labels.append(label)
    private={'counter':41}
    child_code='import json,os,sys; x=json.loads(sys.argv[1]); x["counter"]+=1; print(json.dumps({"pid":os.getpid(),"value":x}))'
    p=run([sys.executable,'-c',child_code,json.dumps(private)]);p.check_returncode();copied=json.loads(p.stdout)
    verify(copied['pid']!=os.getpid(),'child executes in a different process')
    verify(copied['value']['counter']==42,'serialized input can be changed in child')
    verify(private['counter']==41,'child change does not mutate parent Python object')
    memory=SharedMemory(create=True,size=4)
    name=memory.name
    shared_code='''import json,os,struct,sys
from multiprocessing.shared_memory import SharedMemory
m=SharedMemory(name=sys.argv[1],track=False)
try:
 before=struct.unpack('<I',m.buf[:4])[0]
 m.buf[:4]=struct.pack('<I',before+1)
 print(json.dumps({'pid':os.getpid(),'before':before,'after':before+1}))
finally:m.close()
'''
    try:
        memory.buf[:4]=struct.pack('<I',41)
        p=run([sys.executable,'-c',shared_code,name]);p.check_returncode();shared=json.loads(p.stdout)
        verify(shared['pid']!=os.getpid(),'shared-memory accessor is a separate child process')
        verify(shared['before']==41 and shared['after']==42,'explicit shared mapping exposes initial bytes to child')
        verify(struct.unpack('<I',memory.buf[:4])[0]==42,'parent observes published bytes after child exit')
        verify(memory.size>=4,'owner mapping remains usable after child handle closes')
    finally:
        memory.close();memory.unlink()
    try:
        unexpected=SharedMemory(name=name,track=False)
    except FileNotFoundError:
        verify(True,'owner unlink removes the owned shared-memory name')
    else:
        unexpected.close();raise AssertionError('owned mapping name still present after unlink')
    print(json.dumps({'platform':platform.platform(),'compiler':info.stdout+info.stderr,'coroutines':'1.11.0','JVM_target':'17','build_diagnostics':compiled.stdout+compiled.stderr,'Kotlin':kotlin,'Python':{'version':sys.version,'checks':len(labels),'assertions':labels,'private_parent':private,'copied_child':copied,'shared_child':shared},'immutable_dependencies':[{'dependency_path':path,'sha256':digest}for path,digest in sorted(before.items())],'scope':'Twenty Kotlin carrier/TLS/context/pool observations, eight Python process/copy/shared-memory conditions. Named pools explicit and closed; blocking snapshot uses external release, not actual deadlock. Shared memory has one writer and parent reads only after child exit; not an atomic concurrent-memory protocol or hostile-process sandbox proof. SharedMemory track=False only for independently spawned attachers; owner owns unlink. No Java21+ virtual threads/scoped-values, KotlinNative thread locals, process-performance or universal mapping model execution.','cleanup':'Compiler/JVM/Python workers exited; all three owned executors terminate, thread-local values removed/restored and temporary jar removed. Shared mapping handles close and owner unlinks unique name, then absence is checked. Existing public cached jar hashes unchanged; no Gradle daemon/download/cache write, global setting/shared VM/service or foreign resource touched.'},indent=2))

if __name__=='__main__':main()
