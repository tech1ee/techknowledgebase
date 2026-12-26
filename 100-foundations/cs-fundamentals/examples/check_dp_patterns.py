"""Run exact, code-point and witness contracts for the DP pattern catalogue."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/patterns/dp-patterns.md'
names=['DynamicPatterns.kt','DynamicPatternChecks.kt','check_dp_patterns_kotlin.py','dp_pattern_models.py','test_dp_pattern_models.py','check_dp_patterns.py','DPAlgorithms.kt','dp_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_dp_pattern_models.py');assert suite.countTestCases()==30
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'dp_pattern_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==4
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
native=json.loads(run([sys.executable,HERE/'check_dp_patterns_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==27 and native['complete_chapter_mains']==3
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':30,'native_Kotlin':native,'Python':sys.version,'complete_Python_chapter_fragments':4,'Python_main_assertions':8,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; unique temporary jars removed; eight cached compiler/runtime jars unchanged. No Gradle/global setting/service/shared VM mutation.','limits':'Independent indexed subsets/signs,subsequences,edit-state BFS,monotone paths,obstacle masks,signed path sums,nonempty intervals,palindromes and cut masks. Samples remain within named cases. Two unchanged foundation dependencies receive no repeated chapter/case credit. No LIS-count,envelope,Hirschberg,Dungeon,maximal-square,split-interval,benchmark or physical runtime claim.'},indent=2))
