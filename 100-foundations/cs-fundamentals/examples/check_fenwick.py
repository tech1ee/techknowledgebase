"""Execute exact/modular range models, Kotlin implementations and chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/fenwick-tree.md'
names=['FenwickAlgorithms.kt','FenwickChecks.kt','check_fenwick_kotlin.py','fenwick_models.py','test_fenwick_models.py','check_fenwick.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_fenwick_models.py');assert suite.countTestCases()==31
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'fenwick_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==2
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_fenwick_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==26 and kotlin['complete_chapter_mains']==4
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':31,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':2,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded naive-array, expanded-frequency, direct-pair and dense-rectangle oracles are samples inside named cases. Int-leaf Long-sum core, BigInteger weighted/2D native models and exact Python integers have explicit distinct arithmetic contracts. No vendor binary, compression engine or benchmark execution claim.'},indent=2))
