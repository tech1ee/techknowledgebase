"""Bind completed count tests, JVM fixture, chapter fragments and figure to hashes.
Optional argument: Python executable in an existing private plotting environment.
No dependency installation, daemon or global runtime change.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / 'big-o-complexity.md'
PLOT_REQUIREMENTS = ROOT / '100-foundations/cs-foundations/07-graphics-math/examples/plot-requirements.txt'
paths = [HERE/name for name in ['complexity_models.py', 'test_complexity_models.py',
         'ComplexityLab.kt', 'check_complexity_kotlin.py', 'plot_complexity_models.py',
         'check_complexity.py']] + [CHAPTER, PLOT_REQUIREMENTS]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=90)
    assert p.returncode == 0, p.stderr
    return p

inputs = [dict(input_path=str(p.relative_to(ROOT)), sha256=digest(p)) for p in paths]
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_complexity_models.py')
def names(node):
    if isinstance(node, unittest.TestSuite):
        return [name for child in node for name in names(child)]
    return [node.id()]
cases = names(suite)
assert len(cases) == len(set(cases)) == 39
assert unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
main = run([sys.executable, HERE/'complexity_models.py']).stdout
native = json.loads(run([sys.executable, HERE/'check_complexity_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 16
fragments = re.findall(r'```python\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(fragments) == 2
for index, fragment in enumerate(fragments):
    scope = {}
    exec(compile(fragment, str(CHAPTER) + '#python-' + str(index+1), 'exec'), scope)
    if index == 1:
        assert scope['consume_frontier'](list(range(17))) == 17
shell = re.findall(r'```bash\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(shell) == 1
p = subprocess.run(['bash', '-n'], input=shell[0], capture_output=True, text=True)
assert p.returncode == 0
plot = None
if len(sys.argv) > 1:
    plot = json.loads(run([sys.argv[1], HERE/'plot_complexity_models.py']).stdout)
    assert plot['cumulative_counts'][8] == 24
figures = [HERE.parent/'figures'/('complexity-operation-models.'+suffix) for suffix in ['svg','png']]
assert all(p.exists() for p in figures)
assert all(digest(ROOT/item['input_path']) == item['sha256'] for item in inputs)
print(json.dumps(dict(Python_runtime=sys.version, new_named_standard_library_cases=39,
    names=cases, native=native, Python_main=main, chapter_fragments=2,
    fragment_contexts=['complete import/assertion example','function definition plus explicit 17-entry harness'],
    portable_shell='syntax checked; the two Python commands are run separately by this runner',
    plot=plot, inputs=inputs, figures=[dict(file=str(p.relative_to(ROOT)),sha256=digest(p)) for p in figures],
    scope='Declared deterministic operation counts, exact recurrence formulas and finite counterexamples. No timing, bytes/RSS, CPU instruction or runtime growth-factor claim.',
    cleanup='All test/compiler/JVM/plot children exited. Native temporary outputs and plotting configuration directory removed. Existing private plotting environment retained inactive; cached jars unchanged.'), indent=2))
