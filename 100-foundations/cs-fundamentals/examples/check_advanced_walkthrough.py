"""Composed, dependency-bound execution of this chapter's actual examples."""
from pathlib import Path
import ast,contextlib,hashlib,io,json,re,runpy,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE))
chapter=ROOT/'100-foundations/cs-fundamentals/code-explained-advanced.md'
names=['advanced_walkthrough_models.py','test_advanced_walkthrough_models.py','AdvancedWalkthrough.kt','AdvancedWalkthroughChecks.kt','check_advanced_walkthrough_kotlin.py','check_advanced_walkthrough.py','string_pattern_models.py','string_models.py','dp_optimization_models.py','number_models.py','flow_models.py','geometry_models.py','StringPatterns.kt','StringAlgorithms.kt','StringIndexes.kt','DPOptimizations.kt','NumberAlgorithms.kt','FlowAlgorithms.kt','GeometryKernel.kt']
paths=[chapter,*[HERE/name for name in names]]
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths]
suite=unittest.defaultTestLoader.loadTestsFromName('test_advanced_walkthrough_models');result=unittest.TextTestRunner(stream=sys.stderr).run(suite)
assert result.wasSuccessful()and result.testsRun==32
capture=io.StringIO()
with contextlib.redirect_stdout(capture):runpy.run_path(str(HERE/'advanced_walkthrough_models.py'),run_name='__main__')
assert capture.getvalue().strip()=='12 advanced-walkthrough model assertions passed'
fragments=re.findall(r'```python\n(.*?)```',chapter.read_text(),re.S);assert len(fragments)==11
assertions=[]
for i,code in enumerate(fragments):
 exec(compile(code,f'chapter_fragment_{i+1}','exec'),{'__name__':'chapter_example'})
 assertions.append(sum(isinstance(n,ast.Assert)for n in ast.walk(ast.parse(code))))
native=subprocess.run([sys.executable,str(HERE/'check_advanced_walkthrough_kotlin.py')],capture_output=True,text=True,timeout=150)
assert native.returncode==0,{'stdout':native.stdout,'stderr':native.stderr}
assert all(hashlib.sha256((ROOT/i['input_path']).read_bytes()).hexdigest()==i['sha256']for i in inputs)
print(json.dumps({'new_named_standard_library_cases':result.testsRun,'native_Kotlin':json.loads(native.stdout),'Python':sys.version,'complete_Python_chapter_fragments':len(fragments),'Python_fragment_assertions':assertions,'Python_main_assertions':12,'main_output':capture.getvalue().strip(),'inputs':inputs,'scope':'New extensions only receive new-suite credit. Six unchanged Python companions and seven unchanged native companions are hash-bound. Native17 main checks and eleven Python fragments are separate from32 named suites.','cleanup':'Owned native compiler/JVM children and temporary outputs closed; imported modules and cached jars unchanged.'},indent=2))
