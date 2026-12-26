"""Compile the advanced-walkthrough engines and unchanged native matching/index companions.
No Gradle task, download, daemon or global Java setting change.
"""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / '100-foundations/cs-foundations/03-concurrency/examples'))
from check_kotlin_concurrency import jar

def run(args):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise AssertionError({'stdout': result.stdout, 'stderr': result.stderr})
    return result
java = sys.argv[1] if len(sys.argv) > 1 else '/usr/bin/java'
version = '2.4.21'
compiler = jar('org.jetbrains.kotlin', 'kotlin-compiler-embeddable', version)
pom = ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-' + version + '.pom'))[0]).getroot()
ns = {'m': 'http://maven.apache.org/POM/4.0.0'}
deps = [jar(*(item.find('m:' + field, ns).text for field in ['groupId', 'artifactId', 'version'])) for item in pom.findall('m:dependencies/m:dependency', ns)]
annotations = jar('org.jetbrains', 'annotations', '13.0')
stdlib = jar('org.jetbrains.kotlin', 'kotlin-stdlib', version)
jars = set([compiler, *deps, annotations, stdlib])
hashes = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in jars}


chapter=ROOT/'100-foundations/cs-fundamentals/code-explained-advanced.md'
chapter_hash=hashlib.sha256(chapter.read_bytes()).hexdigest()
names=['AdvancedWalkthrough.kt','AdvancedWalkthroughChecks.kt','StringPatterns.kt','StringAlgorithms.kt','StringIndexes.kt','DPOptimizations.kt','NumberAlgorithms.kt','FlowAlgorithms.kt','GeometryKernel.kt','check_advanced_walkthrough_kotlin.py']
inputs=[{'input_path':str((HERE/name).relative_to(ROOT)),'sha256':hashlib.sha256((HERE/name).read_bytes()).hexdigest()}for name in names]
tool=[java,'-Xmx768m','-cp',os.pathsep.join(map(str,[compiler,*deps,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler'];cp=os.pathsep.join(map(str,[stdlib,annotations]))
info=run([*tool,'-version','-no-stdlib','-no-reflect'])
with tempfile.TemporaryDirectory(prefix='tech-string-pattern-native-')as directory:
 d=Path(directory);output=d/'checked.jar'
 result=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',output,*[HERE/name for name in names[:9]]]);assert not result.stderr and not result.stdout
 actual=json.loads(run([java,'-Xmx768m','-cp',str(output)+os.pathsep+cp,'walkthroughstudy.AdvancedWalkthroughChecksKt']).stdout);assert actual['named_Kotlin_conditions']==len(set(actual['names']))==35
 snippets=re.findall(r'```kotlin\n(.*?)```',chapter.read_text(),re.S);assert len(snippets)==1 and snippets[0]==(HERE/'AdvancedWalkthrough.kt').read_text()
 source=d/'Chapter.kt';source.write_text(snippets[0]);target=d/'chapter.jar'
 run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',target,source,*[HERE/name for name in names[2:9]]])
 main=run([java,'-cp',str(target)+os.pathsep+cp,'walkthroughstudy.ChapterKt']).stdout;assert main.strip()=='17 Kotlin advanced-walkthrough main assertions passed'
assert hashlib.sha256(chapter.read_bytes()).hexdigest()==chapter_hash
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
assert all(hashlib.sha256((ROOT/i['input_path']).read_bytes()).hexdigest()==i['sha256']for i in inputs)
print(json.dumps({'compiler':info.stdout+info.stderr,'Java_runtime':run([java,'-version']).stderr,'JVM_target':17,'complete_chapter_mains':1,'Kotlin_main_assertions':17,'chapter_sha256':chapter_hash,'actual':actual,'inputs':inputs,'immutable_dependencies':[{'dependency_path':p,'sha256':h}for p,h in sorted(hashes.items())],'scope':'New interval/subset/tree DP, FFT/NTT, complete HLD/centroid and exact geometry integration. Seven unchanged native companions preserve remaining families; prior suites are not counted as new. UTF16 string positions, exact BigInteger comparisons, field and approximate-real outputs distinct.','cleanup':'Owned compiler/JVM children exited and unique temporary outputs removed; cached jars and imported modules unchanged.'},indent=2))
