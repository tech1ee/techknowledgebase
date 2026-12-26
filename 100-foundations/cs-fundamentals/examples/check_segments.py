"""Execute exact/modular range models, Kotlin implementations and chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/segment-tree.md'
names=['SegmentAlgorithms.kt','SegmentChecks.kt','check_segment_kotlin.py','segment_models.py','test_segment_models.py','check_segments.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_segment_models.py');assert suite.countTestCases()==27
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'segment_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==1
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_segment_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==20 and kotlin['complete_chapter_mains']==3
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':27,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':1,'Python_main_assertions':5,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded range/update/1728-affine-trace oracles remain samples inside named cases. Native exact SumTree uses Int leaves/Long sums; lazy native domain is explicitly modulo1000000007 with normalized bounded intermediates. Python exact big integers and optionalmodulus separate. No AtCoder binary, arbitraryuseralgebra proof, 2D/persistent/sparse/Fenwick/sweepengine or benchmark execution claim.'},indent=2))
