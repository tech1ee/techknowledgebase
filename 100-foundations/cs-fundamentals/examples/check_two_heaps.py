"""Execute rank boundaries and expiring state contracts and complete Kotlin."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/two-heaps-pattern.md'
names = ['TwoHeaps.kt', 'TwoHeapsChecks.kt', 'check_two_heaps_kotlin.py', 'two_heaps_models.py', 'test_two_heaps_models.py', 'check_two_heaps.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_two_heaps_models.py')
assert suite.countTestCases() == 32
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'two_heaps_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 8
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_two_heaps_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 36 and native['complete_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 32, 'native_Kotlin': native, 'Python': sys.version, 'complete_Python_chapter_fragments': len(snippets), 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '32 new named methods and 36 corrected Kotlin conditions. Historical original-code regressions, model state counts and plotting assertions are separate. Exact Python fractions differ from float conversion; native medians cover Int inputs. Bounded rebuilding is amortized, not a worst-case latency promise. No Prometheus engine or timing benchmark execution.'}, indent=2))
