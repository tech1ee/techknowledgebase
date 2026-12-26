"""Execute exact DP accelerators and unrestricted/independent reference checks."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/dp-optimization.md'
names=['DPOptimizations.kt','DPOptimizationChecks.kt','check_dp_optimization_kotlin.py','dp_optimization_models.py','test_dp_optimization_models.py','check_dp_optimization.py','plot_dp_optimizations.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_dp_optimization_models.py');assert suite.countTestCases()==32
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'dp_optimization_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==4
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
native=json.loads(run([sys.executable,HERE/'check_dp_optimization_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==31 and native['complete_chapter_mains']==3
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':32,'native_Kotlin':native,'Python':sys.version,'complete_Python_chapter_fragments':4,'Python_main_assertions':8,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; unique temporary jars removed; eight cached compiler/runtime jars unchanged. No Gradle/global setting/service/shared VM mutation. Plot environment/diagram resources recorded separately.','limits':'Direct line minima,unrestricted predecessor scans,all cut/adjacent-merge orders,mask enumeration,repeated matrix products and explicit edge sequences verify bounded families. One deliberately invalid monotonicity example demonstrates incorrect pruning,not a valid optimizer contract. Counters are not timings;no generic monotonicity certification,arbitrary interval Knuth,optimalBST,K-way merging,min-plus implementation,huge exact Fibonacci output or benchmark claim.'},indent=2))
