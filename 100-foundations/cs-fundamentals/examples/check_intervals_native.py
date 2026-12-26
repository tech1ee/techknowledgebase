"""Compile/run the tutorial's Kotlin/JVM module with read-only cached compiler jars.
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

chapter=ROOT/'100-foundations/cs-fundamentals/patterns/intervals-pattern.md'
chapter_hash=hashlib.sha256(chapter.read_bytes()).hexdigest()
names=['Intervals.kt','IntervalsChecks.kt','IntervalInsert.java','IntervalInsertChecks.java','check_intervals_native.py']
inputs=[{'input_path':str((HERE/name).relative_to(ROOT)),'sha256':hashlib.sha256((HERE/name).read_bytes()).hexdigest()}for name in names]
tool=[java,'-cp',os.pathsep.join(map(str,[compiler,*deps,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler'];cp=os.pathsep.join(map(str,[stdlib,annotations]))
info=run([*tool,'-version','-no-stdlib','-no-reflect'])
javac='/usr/bin/javac';javac_version=run([javac,'-version']).stdout.strip();assert javac_version.startswith('javac 17.'),javac_version
with tempfile.TemporaryDirectory(prefix='tech-interval-native-')as directory:
 d=Path(directory);output=d/'checked.jar';classes=d/'java';classes.mkdir()
 result=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',output,HERE/'Intervals.kt',HERE/'IntervalsChecks.kt']);assert not result.stderr and not result.stdout
 actual=json.loads(run([java,'-cp',str(output)+os.pathsep+cp,'intervals.IntervalsChecksKt']).stdout);assert actual['named_Kotlin_conditions']==len(set(actual['names']))==28
 run([javac,'-Xlint:all','-Werror','-classpath',classes,'-d',classes,HERE/'IntervalInsert.java',HERE/'IntervalInsertChecks.java'])
 jactual=json.loads(run([java,'-ea','-cp',classes,'IntervalInsertChecks']).stdout);assert jactual['named_Java_conditions']==len(set(jactual['names']))==12
 snippets=re.findall(r'```kotlin\n(.*?)```',chapter.read_text(),re.S);jsnippets=re.findall(r'```java\n(.*?)```',chapter.read_text(),re.S)
 assert len(snippets)==len(jsnippets)==1 and snippets[0]==(HERE/'Intervals.kt').read_text()and jsnippets[0]==(HERE/'IntervalInsert.java').read_text()
 source=d/'Chapter.kt';source.write_text(snippets[0]);target=d/'chapter.jar'
 run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',target,source]);kmain=run([java,'-cp',str(target)+os.pathsep+cp,'intervals.ChapterKt']).stdout;assert kmain.strip()=='8 Kotlin interval main assertions passed'
 source=d/'IntervalInsert.java';source.write_text(jsnippets[0]);isolated=d/'java-chapter';isolated.mkdir()
 run([javac,'-Xlint:all','-Werror','-classpath',isolated,'-d',isolated,source]);jmain=run([java,'-ea','-cp',isolated,'IntervalInsert']).stdout;assert jmain.strip()=='4 Java interval main assertions passed'
assert hashlib.sha256(chapter.read_bytes()).hexdigest()==chapter_hash
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in hashes.items())
assert all(hashlib.sha256((ROOT/i['input_path']).read_bytes()).hexdigest()==i['sha256']for i in inputs)
print(json.dumps({'compiler':info.stdout+info.stderr,'Java_runtime':run([java,'-version']).stderr,'javac':javac_version,'JVM_target':17,'complete_chapter_mains':1,'complete_Java_chapter_mains':1,'Kotlin_main_assertions':8,'Java_main_assertions':4,'chapter_sha256':chapter_hash,'actual':actual,'Java_actual':jactual,'inputs':inputs,'immutable_dependencies':[{'dependency_path':p,'sha256':h}for p,h in sorted(hashes.items())],'scope':'Three original Kotlin families and original Java insertion, complete standalone programs. Added readonly/owned union and active-only peak variant; allocated-room one-pop variant preserved. Shape/endpoint/canonical and fresh-row ownership checked. No calendar/SQL engine execution.','cleanup':'Owned Kotlin/JVM/javac children exited; unique temporary jars/classes removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/shared-service mutation.'},indent=2))
