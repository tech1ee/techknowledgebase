"""Run the chapter's actual Python, Java 17 and Kotlin/JVM examples locally.
Uses read-only cached Kotlin compiler dependencies; no installs or Gradle tasks.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent / 'problem-solving-framework.md'
sys.path.insert(0, str(ROOT / '100-foundations/cs-foundations/03-concurrency/examples'))
from check_kotlin_concurrency import jar


def run(args):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise AssertionError(dict(args=list(map(str, args)), stdout=result.stdout, stderr=result.stderr))
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


paths = [HERE / name for name in ['problem_solving.py', 'test_problem_solving.py',
         'ProblemSolving.java', 'ProblemSolving.kt', 'check_problem_solving.py']] + [CHAPTER]
inputs = [dict(input_path=str(path.relative_to(ROOT)), sha256=digest(path)) for path in paths]
# Run the standard-library cases separately from native conditions and snippets.
suite = unittest.defaultTestLoader.discover(str(HERE), pattern='test_problem_solving.py')

def case_names(node):
    if isinstance(node, unittest.TestSuite):
        return [name for child in node for name in case_names(child)]
    return [node.id()]

names = case_names(suite)
assert len(names) == len(set(names)) == 24
result = unittest.TextTestRunner(verbosity=2).run(suite)
assert result.wasSuccessful()
main = run([sys.executable, HERE / 'problem_solving.py'])

version = '2.4.21'
compiler = jar('org.jetbrains.kotlin', 'kotlin-compiler-embeddable', version)
pom = ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-' + version + '.pom'))[0]).getroot()
ns = {'m': 'http://maven.apache.org/POM/4.0.0'}
deps = [jar(*(item.find('m:' + field, ns).text for field in ['groupId', 'artifactId', 'version']))
        for item in pom.findall('m:dependencies/m:dependency', ns)]
annotations = jar('org.jetbrains', 'annotations', '13.0')
stdlib = jar('org.jetbrains.kotlin', 'kotlin-stdlib', version)
jars = set([compiler, *deps, annotations, stdlib])
jar_hashes = {path: digest(path) for path in jars}
java = '/usr/bin/java'
tool = [java, '-cp', os.pathsep.join(map(str, [compiler, *deps, annotations])),
        'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
cp = os.pathsep.join(map(str, [stdlib, annotations]))
compiler_version = run([*tool, '-version', '-no-stdlib', '-no-reflect'])
text = CHAPTER.read_text()
python_fences = re.findall(r'```python\n(.*?)```', text, re.S)
assert len(python_fences) == 3
fragment_results = []
for index, source in enumerate(python_fences, 1):
    scope = {}
    exec(compile(source, str(CHAPTER) + '#python-' + str(index), 'exec'), scope)
    if index == 1:
        assert scope['two_sum_reference']([-1, -2, -3], -4) == (0, 2)
    elif index == 2:
        assert scope['two_sum']([3], 6) is None
        assert scope['two_sum']([1, 1, 4], 5) == (0, 2)
    else:
        assert scope['longest_unique']('abba') == 2
        assert scope['longest_unique']('😀a😀') == 2
    fragment_results.append(dict(language='Python', index=index, context='function definition plus explicit sample assertions'))

with tempfile.TemporaryDirectory(prefix='tech-problem-solving-') as directory:
    directory = Path(directory)
    run(['/usr/bin/javac', '-Werror', '-Xlint:all', '-encoding', 'UTF-8', '--release', '17',
         '-d', directory, HERE / 'ProblemSolving.java'])
    actual_java = json.loads(run([java, '-cp', directory, 'ProblemSolving']).stdout)
    kotlin_fences = re.findall(r'```kotlin\n(.*?)```', text, re.S)
    assert len(kotlin_fences) == 1
    snippet = directory / 'Snippet.kt'
    snippet.write_text('package problemsolving.snippet\n' + kotlin_fences[0] +
                       '\nfun main() { check(longestUniqueUnits("😀a😀") == 3); check(longestUniqueUnits("abba") == 2) }\n')
    output = directory / 'checked.jar'
    run([*tool, '-Werror', '-no-stdlib', '-no-reflect', '-jvm-target', '17',
         '-classpath', cp, '-d', output, HERE / 'ProblemSolving.kt', snippet])
    actual_kotlin = json.loads(run([java, '-cp', str(output) + os.pathsep + cp,
                                   'problemsolving.ProblemSolvingKt']).stdout)
    run([java, '-cp', str(output) + os.pathsep + cp, 'problemsolving.snippet.SnippetKt'])
    fragment_results.append(dict(language='Kotlin/JVM', index=1, context='chapter function plus two sample assertions; package isolation'))
assert actual_java['named_Java_conditions'] == actual_kotlin['named_Kotlin_conditions'] == 14
shell = re.findall(r'```bash\n(.*?)```', text, re.S)
assert len(shell) == 1
syntax = subprocess.run(['bash', '-n'], input=shell[0], text=True, capture_output=True)
assert syntax.returncode == 0
assert all(digest(ROOT / item['input_path']) == item['sha256'] for item in inputs)
assert all(digest(path) == value for path, value in jar_hashes.items())
print(json.dumps(dict(Python_runtime=sys.version, Java_runtime=run([java, '-version']).stderr,
    Kotlin_compiler=compiler_version.stdout + compiler_version.stderr, JVM_target=17,
    standard_library_named_cases=len(names), names=names, actual_Java=actual_java,
    actual_Kotlin=actual_kotlin, Python_main=main.stdout,
    fragments=fragment_results, shell='syntax checked; Python commands executed separately by this runner',
    inputs=inputs, immutable_dependencies=[dict(dependency_path=str(path), sha256=value)
                                          for path, value in sorted(jar_hashes.items())],
    scope='Bounded pair/window reference comparisons and two deliberate wrong variants. Native examples distinguish UTF-16 units and code points on well-formed samples. No grapheme segmenter, other Kotlin target or benchmark execution.',
    cleanup='All children exited; unique temporary classes, jar and snippet sources removed; eight cached jars unchanged; no global settings or services changed.'), indent=2))
