"""Run the existing Kotlin compiler with a caller-supplied kotlin-math1.8JVM jar.
The cached compiler dependencies are read-only; no Gradle task/cache write.
Usage: python3 check_vector_library.py /path/to/kotlin-math-jvm-1.8.0.jar /path/to/JDK21/bin/java
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,zipfile,struct,xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'03-concurrency/examples'))
from check_kotlin_concurrency import jar

def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
 assert p.returncode==0,{'out':p.stdout,'error':p.stderr}
 return p
java=sys.argv[2] if len(sys.argv)>2 else 'java'
java_version=run([java,'-version'])
mathjar=Path(sys.argv[1]).resolve();assert mathjar.name=='kotlin-math-jvm-1.8.0.jar'and mathjar.is_file()
with zipfile.ZipFile(mathjar)as archive:
 class_headers={name:dict(zip(['magic','minor','major'],struct.unpack('>IHH',archive.read(name)[:8])))for name in ['dev/romainguy/kotlin/math/Float3.class','dev/romainguy/kotlin/math/VectorKt.class']}
assert all(x['magic']==0xcafebabe and x['major']==65 for x in class_headers.values())
version='2.4.21';compiler=jar('org.jetbrains.kotlin','kotlin-compiler-embeddable',version)
pom=ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-'+version+'.pom'))[0]).getroot();ns={'m':'http://maven.apache.org/POM/4.0.0'}
deps=[jar(*(x.find('m:'+f,ns).text for f in ['groupId','artifactId','version']))for x in pom.findall('m:dependencies/m:dependency',ns)]
annotations=jar('org.jetbrains','annotations','13.0');stdlib=jar('org.jetbrains.kotlin','kotlin-stdlib',version)
alljars=set([compiler,*deps,annotations,stdlib,mathjar]);hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in alljars}
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':hashlib.sha256((HERE/n).read_bytes()).hexdigest()}for n in ['VectorLibraryContracts.kt','check_vector_library.py']]
tool=[java,'-cp',os.pathsep.join(map(str,[compiler,*deps,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler'];info=run([*tool,'-version','-no-stdlib','-no-reflect'])
with tempfile.TemporaryDirectory(prefix='tech-vector-library-')as td:
 out=Path(td)/'example.jar';cp=os.pathsep.join(map(str,[mathjar,stdlib,annotations]));bad=subprocess.run(list(map(str,[*tool,'-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',Path(td)/'bad.jar',HERE/'VectorLibraryContracts.kt'])),capture_output=True,text=True,timeout=90)
 assert bad.returncode!=0 and 'cannot inline bytecode built with JVM target 21' in bad.stderr
 build=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','21','-classpath',cp,'-d',out,HERE/'VectorLibraryContracts.kt']);assert not build.stdout and not build.stderr
 result=run([java,'-cp',str(out)+os.pathsep+cp,'VectorLibraryContractsKt']);assert not result.stderr;actual=json.loads(result.stdout)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
assert all(hashlib.sha256((HERE.parents[3]/x['input_path']).read_bytes()).hexdigest()==x['sha256']for x in inputs)
print(json.dumps({'compiler':info.stdout+info.stderr,'Java_runtime':java_version.stdout+java_version.stderr,'JVM_target':21,'published_library_class_headers':class_headers,'expected_target17_refusal':{'exit':bad.returncode,'diagnostic':'cannot inline bytecode built with JVM target 21 into bytecode built with JVM target17','scope':'One compatibility refusal despite multiple inline-call diagnostic sites'},'actual':actual,'compile_inputs':inputs,'immutable_dependencies':[{'dependency_path':p,'sha256':h}for p,h in sorted(hashes.items())],'scope':'Installed compiler2.4.21,actualMavenkotlin-mathJVM1.8.0,JVM21. Rawhuge/zero behavior is observed on this JVM implementation; no GLSL/GPU/JS/Native/Wasm outcome or throughput inferred. Local scaled Float3 helper uses unit-component1e-6 tolerance, not universal geometry epsilon.','cleanup':'Compiler/JVM children exited and output jar removed. Cached compiler jars unchanged; supplied uniquely owned public library jar remains for later graphics chapters. No Gradle/global install/service mutation.'},indent=2))
