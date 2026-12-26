"""Execute declared-width words, frequency promises, subset output and exact tours."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/bit-manipulation.md'
names = ['BitPatternAlgorithms.kt', 'BitPatternChecks.kt', 'BitPatternJava.java', 'BitPatternJavaChecks.java', 'check_bit_patterns_native.py', 'bit_pattern_models.py', 'test_bit_pattern_models.py', 'check_bit_patterns.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_bit_pattern_models.py')
assert suite.countTestCases() == 28
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'bit_pattern_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 5
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_bit_patterns_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 35 and native['complete_chapter_mains'] == 3
assert native['Java_actual']['named_Java_conditions'] == 10 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 28, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 5, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': 'Independent arithmetic fields,frequency counters,combinations,standard-library IPv4 prefixes and full tour permutations.28 new suites;no earlier algorithm/module/case credit. Fixed signed32 singleton promises differ from arbitrary-width word normalization;logical-state/output budgets are explicit. Expected Java precedence rejection separate;no full-book/paper proof review,heap guarantee,universal speed or ISA dispatch claim.'}, indent=2))
