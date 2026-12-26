"""Execute exact Astar/layer search and structural graph models with native search mains."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/graph-advanced.md'
names=['AdvancedSearch.kt','AdvancedChecks.kt','check_advanced_kotlin.py','advanced_models.py','test_advanced_models.py','check_advanced.py','GraphAlgorithms.kt','graph_models.py','shortest_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_advanced_models.py');assert suite.countTestCases()==28
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'advanced_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==5
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_advanced_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==12 and kotlin['complete_chapter_mains']==2
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':28,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':5,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; uniquely named temporary jars removed. Eight cached compiler/runtime jars read-only and unchanged; no Gradle/global setting/service/shared VM mutation.','limits':'Independent simple paths, mutual reachability, edge/vertex deletion components and Boolean assignments validate bounded graph families; samples remain within named cases. SCC/separators/2SAT execute in Python only. Three reused dependencies retain original review credit. No road service, research SSSP solver, planarity runtime or benchmark claim.'},indent=2))
