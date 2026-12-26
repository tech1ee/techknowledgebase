"""Use immutable existing local compiler jars; no Gradle daemon/download/cache writes."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('TECH_KOTLIN_CACHE',str(Path.home()/'.gradle/caches/modules-2/files-2.1')))


def jar(group,artifact,version):
    matches=list((CACHE/group/artifact/version).glob('*/'+artifact+'-'+version+'.jar'))
    assert len(matches)==1,f'existing local immutable jar required: {group}:{artifact}:{version}'
    return matches[0]


def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=45)


def main():
    version='2.4.21';compiler=jar('org.jetbrains.kotlin','kotlin-compiler-embeddable',version)
    poms=list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-'+version+'.pom'));assert len(poms)==1
    pom=ET.parse(poms[0]).getroot();ns={'m':'http://maven.apache.org/POM/4.0.0'}
    dependencies=[]
    for dependency in pom.findall('m:dependencies/m:dependency',ns):
        values=[dependency.find('m:'+field,ns).text for field in ('groupId','artifactId','version')]
        dependencies.append(jar(*values))
    annotations=jar('org.jetbrains','annotations','13.0')
    stdlib=jar('org.jetbrains.kotlin','kotlin-stdlib',version)
    coroutines=jar('org.jetbrains.kotlinx','kotlinx-coroutines-core-jvm','1.11.0')
    tool_jars=[compiler,*dependencies,annotations]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in set(tool_jars+[stdlib,coroutines])}
    tool=['java','-cp',os.pathsep.join(map(str,tool_jars)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
    info=run(tool+['-version','-no-stdlib','-no-reflect']);info.check_returncode()
    with tempfile.TemporaryDirectory(prefix='tech-coroutine-') as folder:
        output=Path(folder)/'contracts.jar';classpath=os.pathsep.join(map(str,[stdlib,coroutines,annotations]))
        compiled=run(tool+['-no-stdlib','-no-reflect','-Werror','-jvm-target','17','-classpath',classpath,str(HERE/'ConcurrencyContracts.kt'),'-d',str(output)]);compiled.check_returncode()
        result=run(['java','-cp',os.pathsep.join([str(output),classpath]),'ConcurrencyContractsKt']);result.check_returncode()
        valid=json.loads(result.stdout);assert valid['checks']==14
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in set(tool_jars+[stdlib,coroutines])}
    print(json.dumps({'compiler':info.stdout+info.stderr,'coroutines':'1.11.0','JVM_target':'17','Python_runtime':{'version':sys.version,'GIL_enabled':sys._is_gil_enabled() if hasattr(sys,'_is_gil_enabled') else None},'valid':valid,'build_diagnostics':compiled.stdout+compiled.stderr,'runtime_stderr':result.stderr,'immutable_dependencies':[{'dependency_path':path,'sha256':digest}for path,digest in sorted(before.items())],'scope':'Fourteen native Kotlin coroutine assertions: sequential context changes, view1 permits four suspended in-flight lifetimes, semaphore2 bounds full lifetimes, joins/permits/cancellation cleanup and structured failure. No simultaneous CPU/IO performance, real database connection, IO dispatcher elasticity, JS/Native/Wasm or cancellation of underlying foreign calls tested. Five-second waits bound owned coordination only.','cleanup':'Compiler and JVM children exited; temporary output jar removed. Existing cached public dependency jars read and hashes unchanged. Direct compiler main, no Gradle task/daemon, package install, network resolution, cache write or global setting/shared VM/service change.'},indent=2))

if __name__=='__main__':main()
