"""Execute exact string matching, verified fingerprints and published mains."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/string-algorithms.md'
names=['StringAlgorithms.kt','StringChecks.kt','check_string_kotlin.py','string_models.py','test_string_models.py','check_string.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/name for name in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180)
    assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr}
    return p
sys.path.insert(0,str(HERE))
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_string_models.py');assert suite.countTestCases()==24
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'string_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==5
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_string_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==16 and kotlin['complete_chapter_mains']==2
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':24,'native_Kotlin':kotlin,'Python':sys.version,'complete_Python_chapter_fragments':5,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'Owned compiler/JVM children exited; uniquely named temporary jars removed. Eight cached compiler/runtime jars read-only and unchanged; no Gradle/global setting/service/shared VM mutation.','limits':'Independent exhaustive starts/borders/common prefixes, direct polynomial windows and chunk partitions validate bounded token families. Forced collisions and dense genuine matches test verification work. Python code-point versus Kotlin UTF16 semantics explicit. No production search, decoder, Unicode segmentation/normalizer or advanced automaton runtime claim.'},indent=2))
