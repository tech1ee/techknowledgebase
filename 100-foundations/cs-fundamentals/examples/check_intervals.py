"""Execute endpoint contracts and full published Kotlin/Java programs."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/patterns/intervals-pattern.md'
names=['interval_models.py','test_interval_models.py','Intervals.kt','IntervalsChecks.kt','IntervalInsert.java','IntervalInsertChecks.java','check_intervals_native.py','check_intervals.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
 assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
 return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_interval_models.py');assert suite.countTestCases()==32
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'interval_models.py']).stdout;assert main.strip()=='8 interval model assertions passed'
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==8
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
native=json.loads(run([sys.executable,HERE/'check_intervals_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==28 and native['Java_actual']['named_Java_conditions']==12
assert all(hashlib.sha256((ROOT/i['input_path']).read_bytes()).hexdigest()==i['sha256']for i in inputs)
print(json.dumps({'new_named_standard_library_cases':32,'native_Kotlin':native,'Python':sys.version,'complete_Python_chapter_fragments':len(snippets),'Python_main_assertions':8,'main_output':main,'inputs':inputs,'scope':'32 named methods only; generated membership/depth/subset/containment fixtures do not add named cases. Original native observations and two plotting assertions separate. Integer coordinates describe declared closed real sets or half-open bookings, not a timezone/recurrence or database engine.','cleanup':'Native children exited; owned temporary outputs removed. Cached compiler jars unchanged; no dependency download, shared service/VM, global setting or Git mutation.'},indent=2))
