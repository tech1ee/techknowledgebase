"""Execute precise top-k ranking contracts and complete Kotlin."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/top-k-elements-pattern.md'
names = ['TopK.kt', 'TopKChecks.kt', 'check_top_k_kotlin.py', 'top_k_models.py', 'test_top_k_models.py', 'check_top_k.py', 'heap_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_top_k_models.py')
assert suite.countTestCases() == 28
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'top_k_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 5
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_top_k_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 32 and native['complete_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 28, 'native_Kotlin': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 5, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '28 new named methods; one unchanged reviewed heap module and its old primitive cases/chapter not recredited. Deterministic Python selector allocates O(n); random native selector has no worst-linear fallback. Separate real NumPy API checks are not stdlib suite credit. No distributed search, sketch, live mutable-frequency service or timing benchmark execution.'}, indent=2))
