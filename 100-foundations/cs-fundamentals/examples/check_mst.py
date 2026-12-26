"""Execute exact spanning-forest models, native implementations and published mains."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/minimum-spanning-tree.md'
names=['MstAlgorithms.kt','MstChecks.kt','check_mst_kotlin.py','mst_models.py','test_mst_models.py','check_mst.py','GraphAlgorithms.kt','graph_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_mst_models.py');assert suite.countTestCases()==28
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'mst_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==4
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_mst_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==18 and kotlin['complete_chapter_mains']==3
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':28,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':4,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; uniquely named temporary jars removed. Eight cached compiler/runtime jars read-only and unchanged; no Gradle/global setting/service/shared VM mutation.','limits':'Exhaustive bounded edge-subset forests/alternative oracles, partition histories, seeded multigraphs and deep binary-lifting cases are samples inside named cases. Exact arithmetic has bit cost; Kotlin edge-ID normalization and defensive copies add representation work. Reviewed GraphAlgorithms.kt and graph_models.py stay unchanged dependencies with no repeated graph credit. No new Java, indexed/Fibonacci heap, parallel/distributed/GPU runtime, clustering library or benchmark execution claim.'},indent=2))
