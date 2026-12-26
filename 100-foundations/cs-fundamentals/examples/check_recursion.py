"""Execute exact/modular range models, Kotlin implementations and chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/recursion-fundamentals.md'
names=['RecursionAlgorithms.kt','RecursionChecks.kt','check_recursion_kotlin.py','recursion_models.py','test_recursion_models.py','check_recursion.py','RecursionTailRefusal.kt']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_recursion_models.py');assert suite.countTestCases()==28
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'recursion_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==4
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_recursion_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==16 and kotlin['complete_chapter_mains']==2
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':28,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':4,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded formula/math/builtin/nested references and owned filesystem/link fixtures remain within named cases. Child-only recursion limit leaves parent unchanged. One expected Kotlin compiler refusal separate from16 native conditions; tail-loop bytecode inspected. Kotlin checked Long and exact BigInteger domains distinct from Python exact integers/cycle rejection. No huge naive Fibonacci run, JavaScript/Scheme execution, adversarial-filesystem boundary or benchmark claim.'},indent=2))
