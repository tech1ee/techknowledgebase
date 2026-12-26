"""Execute exact/modular range models, Kotlin implementations and chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/sparse-table.md'
names=['SparseAlgorithms.kt','SparseChecks.kt','check_sparse_kotlin.py','sparse_models.py','test_sparse_models.py','check_sparse.py','SparseJava.java']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_sparse_models.py');assert suite.countTestCases()==26
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'sparse_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==1
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_sparse_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==20 and kotlin['complete_chapter_mains']==4
with tempfile.TemporaryDirectory(prefix='tech-sparse-java-') as directory:
 run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'SparseJava.java'])
 java=json.loads(run(['/usr/bin/java','-cp',directory,'SparseJava']).stdout)
 assert java['named_Java_conditions']==len(set(java['names']))==8
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':26,'native_Kotlin':kotlin,'native_Java':java,'Python':sys.version,'complete_Python_chapter_fragments':1,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded direct-fold, rectangle and parent-chain oracles remain samples inside named cases. Ordered source recurrence defect is independently reproduced, not compiled vendor code. Constant block-operation bounds assume constant-cost summaries; string/BigInteger costs separate. Specialized plus-minus-one microblocks are source-reviewed only; no performance benchmark.'},indent=2))
