"""Compile/run the tutorial's Kotlin/JVM module with read-only cached compiler jars.
No Gradle task, download, daemon or global Java setting change.
"""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / '100-foundations/cs-foundations/03-concurrency/examples'))
from check_kotlin_concurrency import jar

def run(args):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise AssertionError({'stdout': result.stdout, 'stderr': result.stderr})
    return result
java = sys.argv[1] if len(sys.argv) > 1 else '/usr/bin/java'
version = '2.4.21'
compiler = jar('org.jetbrains.kotlin', 'kotlin-compiler-embeddable', version)
pom = ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-' + version + '.pom'))[0]).getroot()
ns = {'m': 'http://maven.apache.org/POM/4.0.0'}
deps = [jar(*(item.find('m:' + field, ns).text for field in ['groupId', 'artifactId', 'version'])) for item in pom.findall('m:dependencies/m:dependency', ns)]
annotations = jar('org.jetbrains', 'annotations', '13.0')
stdlib = jar('org.jetbrains.kotlin', 'kotlin-stdlib', version)
jars = set([compiler, *deps, annotations, stdlib])
hashes = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in jars}
chapter = ROOT / '100-foundations/cs-fundamentals/patterns/cyclic-sort-pattern.md'
chapter_hash = hashlib.sha256(chapter.read_bytes()).hexdigest()
inputs = [{'input_path': str((HERE / name).relative_to(ROOT)), 'sha256': hashlib.sha256((HERE / name).read_bytes()).hexdigest()} for name in ['CyclicPlacement.kt', 'CyclicPlacementChecks.kt', 'check_cyclic_placement_kotlin.py']]
tool = [java, '-cp', os.pathsep.join(map(str, [compiler, *deps, annotations])), 'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
cp = os.pathsep.join(map(str, [stdlib, annotations]))
info = run([*tool, '-version', '-no-stdlib', '-no-reflect'])
with tempfile.TemporaryDirectory(prefix='tech-cyclic-placement-native-') as directory:
    output = Path(directory) / 'checked.jar'
    result = run([*tool, '-Werror', '-no-stdlib', '-no-reflect', '-jvm-target', '17', '-classpath', cp, '-d', output, HERE / 'CyclicPlacement.kt', HERE / 'CyclicPlacementChecks.kt'])
    assert not result.stdout and (not result.stderr)
    actual = json.loads(run([java, '-cp', str(output) + os.pathsep + cp, 'cyclicplacement.CyclicPlacementChecksKt']).stdout)
    assert actual['named_Kotlin_conditions'] == len(set(actual['names'])) == 24, actual
    snippets = re.findall('```kotlin\\n(.*?)```', chapter.read_text(), re.S)
    assert len(snippets) == 1
    assert snippets[0] == (HERE / "CyclicPlacement.kt").read_text()
    for i, code in enumerate(snippets):
        source = Path(directory) / f'Chapter{i}.kt'
        source.write_text(code)
        target = Path(directory) / f'chapter{i}.jar'
        run([*tool, '-Werror', '-no-stdlib', '-no-reflect', '-jvm-target', '17', '-classpath', cp, '-d', target, source])
        run([java, '-cp', str(target) + os.pathsep + cp, f'cyclicplacement.Chapter{i}Kt'])
assert hashlib.sha256(chapter.read_bytes()).hexdigest() == chapter_hash
assert all((hashlib.sha256(Path(path).read_bytes()).hexdigest() == value for path, value in hashes.items()))
assert all((hashlib.sha256((ROOT / item['input_path']).read_bytes()).hexdigest() == item['sha256'] for item in inputs))
print(json.dumps({'compiler': info.stdout + info.stderr, 'Java_runtime': run([java, '-version']).stderr, 'JVM_target': 17, 'complete_chapter_mains': len(snippets), 'chapter_sha256': chapter_hash, 'actual': actual, 'inputs': inputs, 'immutable_dependencies': [{'dependency_path': path, 'sha256': value} for path, value in sorted(hashes.items())], 'scope': 'All original seven dense-key families plus copy/unique/excess adapters. Range guards before writes, shape guards after placement, Long n+1 answer and restored home-sign marking. One output accumulator per report, no hidden index list. Complete standalone native source.', 'cleanup': 'Compiler/JVM children exited and unique temporary jars removed; eight cached compiler/runtime jars unchanged. No Gradle, global settings or shared-service mutation.'}, indent=2))
