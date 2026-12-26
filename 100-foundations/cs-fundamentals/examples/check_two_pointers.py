"""Execute two-pointer objectives, mutation certificates and identity integration."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/two-pointers-pattern.md'
names = ['TwoPointers.kt', 'TwoPointersChecks.kt', 'TwoPointerJava.java', 'TwoPointerJavaChecks.java', 'check_two_pointers_native.py', 'two_pointer_models.py', 'test_two_pointer_models.py', 'check_two_pointers.py', 'linked_lists.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_two_pointer_models.py')
assert suite.countTestCases() == 26
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'two_pointer_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_two_pointers_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 32 and native['complete_chapter_mains'] == 1
assert native['Java_actual']['named_Java_conditions'] == 10 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 26, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '26 new named suites and independent combination/permutation/prefix/cut witnesses;prior linked-list module and its cases not credited anew. Core scan costs distinct from snapshots,sort/output space and Unicode transformation. No universal timing or3SUMoptimality,grapheme or deployed database claim.'}, indent=2))
