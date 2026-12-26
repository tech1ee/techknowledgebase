"""Execute DP references, chapter programs and exact Kotlin/Java contracts."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/dynamic-programming.md'
names=['DPAlgorithms.kt','DPChecks.kt','DPJava.java','DPJavaChecks.java','check_dp_native.py','dp_models.py','test_dp_models.py','check_dp.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_dp_models.py');assert suite.countTestCases()==30
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'dp_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==5
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
native=json.loads(run([sys.executable,HERE/'check_dp_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==16 and native['complete_chapter_mains']==2
assert native['Java_actual']['named_Java_conditions']==12 and native['complete_Java_chapter_mains']==2
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':30,'native_Kotlin_Java':native,'Python':sys.version,'complete_Python_chapter_fragments':5,'Python_main_assertions':8,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.','limits':'Independent compositions,BFS,ordered words,multiplicity vectors,indexed subsets,common subsequences and dependency/cycle certificates verify bounded inputs. Counting samples and repeated executions add no named case credit. No large naive Fibonacci run,wall-clock speedup,tree/interval/TSP implementation or language benchmark claim.'},indent=2))
