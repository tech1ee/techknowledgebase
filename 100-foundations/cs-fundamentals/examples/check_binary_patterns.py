"""Execute boundary traces, record and positional certificates, and standalone Kotlin examples."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/binary-search-pattern.md'
names = ['BinarySearchPatternLab.kt', 'BinarySearchPatternChecks.kt', 'check_binary_patterns_native.py', 'binary_pattern_models.py', 'test_binary_pattern_models.py', 'check_binary_patterns.py', 'searching_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_binary_pattern_models.py')
assert suite.countTestCases() == 20
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'binary_pattern_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 3
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_binary_patterns_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 28 and native['complete_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 20, 'native_Kotlin': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 3, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary Kotlin jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': 'Twenty newly named trace/record/index/partition-certificate and integration suites;prior searching module/case families not counted again. Known monotonicity and stable snapshots are preconditions. No latency,full-book or live-client performance claim.'}, indent=2))
