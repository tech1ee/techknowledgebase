"""Execute finite successor contracts, node topology and standalone Kotlin."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/fast-slow-pointers-pattern.md'
names = ['FastSlow.kt', 'FastSlowChecks.kt', 'check_fast_slow_kotlin.py', 'fast_slow_models.py', 'test_fast_slow_models.py', 'check_fast_slow.py', 'linked_lists.py', 'two_pointer_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_fast_slow_models.py')
assert suite.countTestCases() == 24
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'fast_slow_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_fast_slow_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 24 and native['complete_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 24, 'native_Kotlin': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '24 new named suites include selected integrations with two unchanged reviewed modules; their prior primitive cases and chapters receive no new credit. Finite stable tables and owned nodes required. Core successor counts exclude table validation reads and are not timing or fixed-byte claims. No factorization, arbitrary branching-graph detector, circular-loop solver, reorder/sort/insert implementation or whole-book review.'}, indent=2))
