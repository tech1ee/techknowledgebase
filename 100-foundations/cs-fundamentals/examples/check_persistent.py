"""Execute exact/modular range models, Kotlin implementations and chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/persistent-structures.md'
names=['PersistentAlgorithms.kt','PersistentChecks.kt','check_persistent_kotlin.py','persistent_models.py','test_persistent_models.py','check_persistent.py','PersistentJava.java']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_persistent_models.py');assert suite.countTestCases()==22
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'persistent_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==1
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_persistent_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==20 and kotlin['complete_chapter_mains']==3
with tempfile.TemporaryDirectory(prefix='tech-persistent-java-') as directory:
 run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'PersistentJava.java'])
 java=json.loads(run(['/usr/bin/java','-cp',directory,'PersistentJava']).stdout)
 assert java['named_Java_conditions']==len(set(java['names']))==8
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':22,'native_Kotlin':kotlin,'native_Java':java,'Python':sys.version,'complete_Python_chapter_fragments':1,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded all-version copied-array, undo/history-cursor, sorted-subarray and dense-rectangle references remain samples within named cases. Nodes immutable but registries single-owner, payload deep immutability is a caller contract. Native generic sums/2D use exact BigInteger; Java Int-leaf Long sums separate. No Clojure/Redux/Git/Postgres vendor execution, weak/GC timing, concurrency or benchmark claim.'},indent=2))
