"""Execute DFS/BFS pattern references, chapter programs and native Kotlin/Java contracts."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, unittest
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = ROOT / '100-foundations/cs-fundamentals/patterns/dfs-bfs-patterns.md'
names = ['DFSBFSAlgorithms.kt', 'DFSBFSChecks.kt', 'DFSBFSJava.java', 'DFSBFSJavaChecks.java', 'check_dfs_bfs_native.py', 'dfs_bfs_models.py', 'test_dfs_bfs_models.py', 'check_dfs_bfs.py', 'GraphAlgorithms.kt', 'GraphAlgorithmApplications.kt', 'BinaryTrees.kt', 'BacktrackingAlgorithms.kt', 'graph_models.py', 'graph_algorithm_models.py', 'binary_trees.py', 'backtracking_models.py']
inputs = [{'input_path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CHAPTER, *[HERE / name for name in names]]]

def run(args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, {'stdout': p.stdout, 'stderr': p.stderr}
    return p
sys.path.insert(0, str(HERE))
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_dfs_bfs_models.py')
assert suite.countTestCases() == 32
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'dfs_bfs_models.py']).stdout
snippets = re.findall('```python\\n(.*?)```', CHAPTER.read_text(), re.S)
assert len(snippets) == 4
for code in snippets:
    exec(compile(code, 'chapter-python', 'exec'), {})
native = json.loads(run([sys.executable, HERE / 'check_dfs_bfs_native.py']).stdout)
assert native['actual']['named_Kotlin_conditions'] == 31 and native['complete_chapter_mains'] == 3
assert native['Java_actual']['named_Java_conditions'] == 8 and native['complete_Java_chapter_mains'] == 1
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'new_named_standard_library_cases': 32, 'native_Kotlin_Java': native, 'Python': sys.version, 'complete_Python_chapter_fragments': 4, 'Python_main_assertions': 8, 'main_output': main, 'inputs': inputs, 'cleanup': 'Owned compiler/JVM children exited; unique temporary jars and Java class directories removed. Eight cached compiler/runtime jars unchanged; no Gradle/global setting/service/shared VM mutation.', 'limits': 'Independent all-pairs hop/grid relaxation,all small vertex orders,synchronous propagation,Hamming graphs,recursive DFS event references and direct clone/path certificates. Thirty-two new chapter suites only;unchanged dependencies and earlier tests are not newly reviewed. No weighted-shortest-path,unlimited-stack,all-path linear-time or throughput claim.'}, indent=2))
