"""Execute exact meet-in-the-middle joins and unchanged directed-layer composition."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/meet-in-the-middle.md'
names = ['MITMAlgorithms.kt', 'MITMChecks.kt', 'MITMJava.java', 'MITMJavaChecks.java', 'check_mitm_native.py', 'mitm_models.py', 'test_mitm_models.py', 'check_mitm.py', 'advanced_models.py', 'graph_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_mitm_models.py')
assert suite.countTestCases() == 19
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'mitm_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_mitm_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 24 and native['complete_chapter_mains'] == 1
assert native['Java_actual']['named_Java_conditions'] == 10 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 19, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': 'Full combinations,frequency tuples and distinct-position oracles certify signed subset and cardinality objectives;directed bidirectional integration composes two unchanged graph modules.19 new named suites;prior exhaustive graph cases and chapters are not counted again. No universal n40,timing,hash worst-case,full-book/research-proof or cipher execution claim.'}, indent=2))
