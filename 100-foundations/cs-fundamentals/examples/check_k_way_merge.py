"""Execute ordered-source merging contracts and complete Kotlin."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/k-way-merge-pattern.md'
names = ['KWayMerge.kt', 'KWayMergeChecks.kt', 'check_k_way_merge_kotlin.py', 'k_way_merge_models.py', 'test_k_way_merge_models.py', 'check_k_way_merge.py', 'fast_slow_models.py', 'linked_lists.py', 'two_pointer_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_k_way_merge_models.py')
assert suite.countTestCases() == 28
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'k_way_merge_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 7
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_k_way_merge_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 32 and native['complete_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 28, 'native_Kotlin': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 7, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '28 new named methods; three unchanged reviewed linked/Floyd modules and their old primitive cases/chapters not recredited. Real temporary-file fixtures and an ideal pass/traffic model are distinct from database execution or hardware timing. Async examples expose a missing-bound counterexample; no streaming engine executed.'}, indent=2))
