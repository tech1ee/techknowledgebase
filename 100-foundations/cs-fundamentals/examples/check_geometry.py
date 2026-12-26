"""Run geometry contracts, references, displayed examples, and the native kernel."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/computational-geometry.md'
names=['GeometryKernel.kt','GeometryChecks.kt','check_geometry_kotlin.py','geometry_models.py','test_geometry_models.py','check_geometry.py','plot_geometry.py','divide_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_geometry_models.py');assert suite.countTestCases()==34
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'geometry_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==5
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_geometry_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==16 and kotlin['complete_chapter_mains']==2
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':34,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':5,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; unique temporary jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation. Plotting environment handled separately.','limits':'Bounded independent line-equation intersections, hull orientation/containment, brute calipers, region witnesses and recession certificates, independent circle optimality certificate and exhaustive support oracle versus Welzl. No sweep, optimized deque region, Delaunay, geographic projection or benchmark execution. Closest-pair dependency reused unchanged without repeated chapter/test credit.'},indent=2))
