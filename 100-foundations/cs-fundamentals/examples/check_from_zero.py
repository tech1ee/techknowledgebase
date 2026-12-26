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
inputs=[{'input_path':str((HERE/name).relative_to(ROOT)),'sha256':hashlib.sha256((HERE/name).read_bytes()).hexdigest()}for name in ['FromZeroAlgorithms.kt','FromZeroChecks.kt','check_from_zero.py']]
chapter=HERE.parent/'code-explained-from-zero.md'
inputs.append({'input_path':str(chapter.relative_to(ROOT)),'sha256':hashlib.sha256(chapter.read_bytes()).hexdigest()})
tool=[java,'-cp',os.pathsep.join(map(str,[compiler,*deps,annotations])),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
cp=os.pathsep.join(map(str,[stdlib,annotations]))
info=run([*tool,'-version','-no-stdlib','-no-reflect'])
negative=[
    ('val_reassignment','fun bad() { val fixed=1; fixed=2; println(fixed) }','cannot be reassigned'),
    ('implicit_long_to_int','fun bad() { val wide:Long=1; val narrow:Int=wide; println(narrow) }','type mismatch'),
    ('nullable_member_access','fun bad(text:String?) { println(text.length) }','only safe'),
    ('read_only_list_add','fun bad() { val values:List<Int> = listOf(1); values.add(2) }','unresolved reference'),
]
refusals=[]
with tempfile.TemporaryDirectory(prefix='tech-from-zero-kotlin-')as directory:
    directory=Path(directory)
    output=directory/'tutorial.jar'
    snippets = re.findall(r'```kotlin\n(.*?)```', chapter.read_text(), re.S)
    assert len(snippets) == 6
    snippet_files = []
    for index, code in enumerate(snippets, 1):
        if 'fun main()' not in code:
            code = 'fun main() {\nval values = intArrayOf(3,1,4)\n' + code + '\ncheck(best == 4)\n}\n'
        path = directory / ('Snippet' + str(index) + '.kt')
        path.write_text('package fromzero.snippets.s' + str(index) + '\n\n' + code)
        snippet_files.append(path)
    build=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',output,HERE/'FromZeroAlgorithms.kt',HERE/'FromZeroChecks.kt',*snippet_files])
    assert not build.stdout and not build.stderr
    execution=run([java,'-cp',str(output)+os.pathsep+cp,'fromzero.FromZeroChecksKt'])
    assert not execution.stderr
    actual=json.loads(execution.stdout)
    assert len(actual['names'])==len(set(actual['names']))==actual['named_Kotlin_checks']
    for name,source,diagnostic in negative:
        path=directory/(name+'.kt');path.write_text(source+'\n')
        result=subprocess.run(list(map(str,[*tool,'-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',directory/(name+'.jar'),path])),capture_output=True,text=True,timeout=90)
        assert result.returncode!=0 and diagnostic in result.stderr.lower(),result.stderr
        refusals.append({'name':name,'exit':result.returncode,'matched_diagnostic':diagnostic})
    snippet_results=[]
    for index in range(1,len(snippet_files)+1):
        result=run([java,'-cp',str(output)+os.pathsep+cp,'fromzero.snippets.s'+str(index)+'.Snippet'+str(index)+'Kt'])
        assert not result.stderr
        snippet_results.append({'index':index,'output':result.stdout,'context':'nonempty sample and best==4 harness'if index==3 else'complete independent main with package isolation only'})
    shell=re.findall(r'```bash\n(.*?)```',chapter.read_text(),re.S)
    assert len(shell)==1
    syntax=subprocess.run(['bash','-n'],input=shell[0],capture_output=True,text=True)
    assert syntax.returncode==0

assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest()==value for path,value in hashes.items())
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'compiler':info.stdout+info.stderr,'Java_runtime':run([java,'-version']).stderr,'JVM_target':17,'actual':actual,'chapter_snippets':snippet_results,'complete_independent_chapter_mains':5,'contextual_excerpts':1,'portable_shell_example':'bash syntax checked; PATH kotlinc packaging command not claimed run by this direct compiler runner','compiler_refusals':refusals,'compile_inputs':inputs,'immutable_dependencies':[{'dependency_path':path,'sha256':value}for path,value in sorted(hashes.items())],'scope':'Actual Kotlin/JVM execution with bounded independent sort/subset/Floyd-Warshall/partition/range oracles. Multiple samples are within named conditions, not additional cases. No Android/iOS/JS/Native/Wasm execution or benchmark claim.','cleanup':'Compiler/JVM children exited, unique temporary source/jar outputs removed, cached compiler jars unchanged. No Gradle/global installation/service mutation.'},indent=2))
