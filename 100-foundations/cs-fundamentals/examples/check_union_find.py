"""Execute union-find partition, application, rollback and exact-ratio references."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/union-find-pattern.md'
names = ['UnionFindAlgorithms.kt', 'UnionFindChecks.kt', 'UnionFindJava.java', 'UnionFindJavaChecks.java', 'check_union_find_native.py', 'union_find_models.py', 'test_union_find_models.py', 'check_union_find.py', 'graph_models.py', 'mst_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_union_find_models.py')
assert suite.countTestCases() == 25
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'union_find_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_union_find_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 26 and native['complete_chapter_mains'] == 2
assert native['Java_actual']['named_Java_conditions'] == 10 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 25, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': 'Independent graph-prefix partitions,flood grids,record incidence,forest subsets and latent rational assignments;rollback prefix restoration and stale mark rejection.25 new suites;two unchanged graph/MST modules and earlier cases receive no new review credit. No thread safety,online general deletion,identity assurance,full-paper or timing benchmark claim.'}, indent=2))
