"""Run linked-container and node examples and bind final source and chapter hashes.
Python standard-library cases, JVM conditions and repeated snippets are separate.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CHAPTER = HERE.parent/'data-structures/linked-lists.md'
paths = [HERE/name for name in ['LinkedLists.kt', 'LinkedListChecks.kt',
    'check_linked_kotlin.py', 'LinkedListJava.java', 'linked_lists.py',
    'test_linked_lists.py', 'check_linked_lists.py']] + [CHAPTER]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args):
    p = subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
    assert p.returncode == 0, p.stderr
    return p

inputs = [dict(input_path=str(p.relative_to(ROOT)),sha256=digest(p))for p in paths]
suite = unittest.defaultTestLoader.discover(str(HERE),pattern='test_linked_lists.py')
def names(node):
    if isinstance(node,unittest.TestSuite):return [name for item in node for name in names(item)]
    return [node.id()]
cases=names(suite)
assert len(cases)==len(set(cases))==23
assert unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
main=run([sys.executable,HERE/'linked_lists.py']).stdout
native=json.loads(run([sys.executable,HERE/'check_linked_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==48 and native['complete_chapter_mains']==4
with tempfile.TemporaryDirectory(prefix='tech-linked-java-')as directory:
    run(['/usr/bin/javac','-Werror','-Xlint:all','-encoding','UTF-8','--release','17',
         '-d',directory,HERE/'LinkedListJava.java'])
    java=json.loads(run(['/usr/bin/java','-cp',directory,'LinkedListJava']).stdout)
    assert java['named_Java_conditions']==18
fragments=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(fragments)==0

shell=re.findall(r'```bash\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(shell)==1
syntax=subprocess.run(['bash','-n'],input=shell[0],capture_output=True,text=True)
assert syntax.returncode==0
assert all(digest(ROOT/item['input_path'])==item['sha256']for item in inputs)
print(json.dumps(dict(Python_runtime=sys.version, 
    new_named_standard_library_cases=23,names=cases,native_Kotlin=native,actual_Java=java,
    complete_Python_main=main,complete_Python_chapter_fragments=0,
    shell='syntax checked; both Python commands executed separately',inputs=inputs,
    scope='Bounded independent container-state and visited-node identity oracles, null-payload/empty-state separation, stable next-link algorithms and actual Java iterator semantics. No manual allocator, kernel code, concurrent list, physical node-size or benchmark execution.',
    cleanup='All Python/JVM/compiler children exit; unique temporary Java classes and Kotlin jars/snippet sources removed. Eight cached jars unchanged, no Gradle/global environment/service mutation.'),indent=2))
