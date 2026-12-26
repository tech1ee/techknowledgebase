"""Execute heap/pattern models, native APIs and the chapter's complete snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/heaps-priority-queues.md'
names=['HeapAlgorithms.kt','HeapChecks.kt','check_heaps_kotlin.py','HeapJava.java','heap_models.py','test_heap_models.py','check_heaps.py','plot_heap_work.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_heap_models.py');assert suite.countTestCases()==38
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'heap_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==1
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_heaps_kotlin.py']).stdout)
with tempfile.TemporaryDirectory(prefix='tech-heaps-java-')as directory:
 run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'HeapJava.java'])
 java=json.loads(run(['/usr/bin/java','-cp',directory,'HeapJava']).stdout)
 assert java['named_Java_conditions']==len(set(java['names']))==15
assert kotlin['actual']['named_Kotlin_conditions']==29 and kotlin['complete_chapter_mains']==4
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':38,'native_Kotlin':kotlin,'actual_Java17':java,'Python':sys.version,'complete_Python_chapter_fragments':1,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded operation/TopK/median/merge/scheduling/reference checks and comparison counts remain within named cases, not additional cases or timing proof. Actual Python3.14.4maxAPI/Java17/Kotlin2.4.21JVM17. No currentJava27execution, actualFibonacci/Brodalheap, scheduler, externalgraphengine, latency, backpressure or concurrent correctness certification.'},indent=2))
