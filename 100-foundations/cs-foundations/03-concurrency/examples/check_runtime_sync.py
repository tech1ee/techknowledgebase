"""Synchronization contracts using owned coroutine scopes and workers."""
from pathlib import Path
import hashlib
import json
import os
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
    with tempfile.TemporaryDirectory(prefix='tech-runtime-sync-') as folder:
        output=Path(folder)/'contracts.jar';classpath=os.pathsep.join(map(str,[stdlib,coroutines,annotations]))
        compiled=run(tool+['-no-stdlib','-no-reflect','-Werror','-jvm-target','17','-classpath',classpath,str(HERE/'SynchronizationContracts.kt'),'-d',str(output)]);compiled.check_returncode()
        p=run(['java','-cp',os.pathsep.join([str(output),classpath]),'SynchronizationContractsKt']);p.check_returncode();kotlin=json.loads(p.stdout)
        assert kotlin['checks']==41,kotlin
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in set(jars)}
    print(json.dumps({'compiler':info.stdout+info.stderr,'coroutines':'1.11.0','JVM_target':'17','build_diagnostics':compiled.stdout+compiled.stderr,'Kotlin':kotlin,'immutable_dependencies':[{'dependency_path':path,'sha256':digest}for path,digest in sorted(before.items())],'scope':'Controlled coroutine/atomic/API contracts and forced actual StateFlow CAS retry. Not a performance benchmark, schedule proof, native-memory reclamation implementation or current Java27 execution.','cleanup':'Owned scopes join; cancellation holders release mutex/permit, channel cancels, two-worker executor terminates and temporary jar is removed. Cached dependency hashes unchanged; no Gradle daemon, downloads, shared service or global setting.'},indent=2))

if __name__=='__main__':main()
