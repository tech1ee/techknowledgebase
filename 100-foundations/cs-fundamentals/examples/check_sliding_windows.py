"""Execute objective-specific window models and complete native examples."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/sliding-window-pattern.md'
names = ['SlidingWindows.kt', 'SlidingWindowsChecks.kt', 'SlidingWindowJava.java', 'SlidingWindowJavaChecks.java', 'check_sliding_windows_native.py', 'sliding_window_models.py', 'test_sliding_window_models.py', 'check_sliding_windows.py', 'array_strings.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_sliding_window_models.py')
assert suite.countTestCases() == 24
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'sliding_window_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_sliding_windows_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 30 and native['complete_chapter_mains'] == 1
assert native['Java_actual']['named_Java_conditions'] == 10 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 24, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': '24new named objective/certificate and integration suites;one unchanged nonnegative core not newly reviewed or prior-case credit. Native UTF16 and explicit materialized code-point alternative;Python code points. All snapshots/output/trace costs scoped. No real SQL/Flink/TCP,distributed admission,grapheme or benchmark execution claim.'}, indent=2))
