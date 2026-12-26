"""Compile/run the tutorial's Kotlin/JVM module with read-only cached compiler jars.
No Gradle task, download, daemon or global Java setting change.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile,xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'100-foundations/cs-foundations/03-concurrency/examples'))
from check_kotlin_concurrency import jar

def run(args):
    result=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
    if result.returncode:
        raise AssertionError({'stdout':result.stdout,'stderr':result.stderr})
    return result

java=sys.argv[1] if len(sys.argv)>1 else '/usr/bin/java'
version='2.4.21'
compiler=jar('org.jetbrains.kotlin','kotlin-compiler-embeddable',version)
pom=ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-'+version+'.pom'))[0]).getroot()
ns={'m':'http://maven.apache.org/POM/4.0.0'}
deps=[jar(*(item.find('m:'+field,ns).text for field in ['groupId','artifactId','version']))for item in pom.findall('m:dependencies/m:dependency',ns)]
annotations=jar('org.jetbrains','annotations','13.0')
stdlib=jar('org.jetbrains.kotlin','kotlin-stdlib',version)
jars=set([compiler,*deps,annotations,stdlib])
hashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest()for path in jars}
chapter=ROOT/'100-foundations/cs-fundamentals/algorithms/recursion-fundamentals.md'
chapter_hash=hashlib.sha256(chapter.read_bytes()).hexdigest()
inputs=[{'input_path':str((HERE/name).relative_to(ROOT)),'sha256':hashlib.sha256((HERE/name).read_bytes()).hexdigest()}for name in ['RecursionAlgorithms.kt','RecursionChecks.kt','check_recursion_kotlin.py','RecursionTailRefusal.kt']]
tool=[java,'-cp',os.pathsep.join(map(str,[compiler,*deps,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
cp=os.pathsep.join(map(str,[stdlib,annotations]))
info=run([*tool,'-version','-no-stdlib','-no-reflect'])
with tempfile.TemporaryDirectory(prefix='tech-recursion-kotlin-') as directory:
    output=Path(directory)/'checked.jar'
    result=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',output,HERE/'RecursionAlgorithms.kt',HERE/HERE/'RecursionChecks.kt'])
    assert not result.stdout and not result.stderr
    actual=json.loads(run([java,'-cp',str(output)+os.pathsep+cp,'recursions.RecursionChecksKt']).stdout)
    assert actual['named_Kotlin_conditions']==len(set(actual['names']))==16,actual
    bytecode=run(['/usr/bin/javap','-p','-c','-classpath',str(output),'recursions.RecursionAlgorithmsKt']).stdout
    body=bytecode.split('private static final long sumLoop(')[1].split('public static final')[0]
    assert 'goto' in body and '// Method sumLoop:' not in body
    refusal=subprocess.run(list(map(str,[*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',Path(directory)/'refused.jar',HERE/'RecursionTailRefusal.kt'])),capture_output=True,text=True,timeout=90)
    assert refusal.returncode!=0 and 'tail' in refusal.stderr.lower() and 'warnings found' in refusal.stderr




    snippets=re.findall(r'```kotlin\n(.*?)```',chapter.read_text(),re.S)
    assert len(snippets)==2
    for i,code in enumerate(snippets):
        source=Path(directory)/('Snippet'+str(i)+'.kt')
        source.write_text('package snippet'+str(i)+'\n'+code)
        jarfile=Path(directory)/('snippet'+str(i)+'.jar')
        run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',str(output)+os.pathsep+cp,'-d',jarfile,source])
        run([java,'-cp',str(jarfile)+os.pathsep+str(output)+os.pathsep+cp,'snippet'+str(i)+'.Snippet'+str(i)+'Kt'])
assert hashlib.sha256(chapter.read_bytes()).hexdigest()==chapter_hash
assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest()==value for path,value in hashes.items())
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'compiler':info.stdout+info.stderr,'Java_runtime':run([java,'-version']).stderr,'JVM_target':17,'complete_chapter_mains':2,'chapter_sha256':chapter_hash,'actual':actual,'tail_worker_bytecode':body,'expected_compiler_refusals':1,'refusal_diagnostics':refusal.stderr,'inputs':inputs,'immutable_dependencies':[{'dependency_path':path,'sha256':value}for path,value in sorted(hashes.items())],'scope':'Actual validated recursive/tail-loop sums, exact BigInteger factorial/power/Fibonacci, memo entries/misses/active-depth counters and iterative nested continuations. Checked Long nested totals under finite-acyclic-input contract; no universal stack-depth, browser TCO or runtime-performance claim.','cleanup':'Compiler/JVM children exited; unique temporary jar removed; eight cached compiler/runtime jars unchanged. No Gradle/global setting or service mutation.'},indent=2))
