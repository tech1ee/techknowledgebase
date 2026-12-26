"""Run stack/queue examples and bind final source and chapter hashes.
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
CHAPTER = HERE.parent/'data-structures/stacks-queues.md'
paths = [HERE/name for name in ['StacksQueues.kt', 'StackQueueChecks.kt',
    'check_stacks_kotlin.py', 'StackQueueJava.java', 'stacks_queues.py',
    'test_stacks_queues.py', 'check_stacks_queues.py']] + [CHAPTER]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args):
    p = subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=90)
    assert p.returncode == 0, p.stderr
    return p

inputs = [dict(input_path=str(p.relative_to(ROOT)),sha256=digest(p))for p in paths]
suite = unittest.defaultTestLoader.discover(str(HERE),pattern='test_stacks_queues.py')
def names(node):
    if isinstance(node,unittest.TestSuite):return [name for item in node for name in names(item)]
    return [node.id()]
cases=names(suite)
assert len(cases)==len(set(cases))==32
assert unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
main=run([sys.executable,HERE/'stacks_queues.py']).stdout
native=json.loads(run([sys.executable,HERE/'check_stacks_kotlin.py']).stdout)
assert native['actual']['named_Kotlin_conditions']==44 and native['complete_chapter_mains']==4
with tempfile.TemporaryDirectory(prefix='tech-stacks-java-')as directory:
    run(['/usr/bin/javac','-Werror','-Xlint:all','-encoding','UTF-8','--release','17',
         '-d',directory,HERE/'StackQueueJava.java'])
    java=json.loads(run(['/usr/bin/java','-cp',directory,'StackQueueJava']).stdout)
    assert java['named_Java_conditions']==22
fragments=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(fragments)==2
for index,fragment in enumerate(fragments,1):
    exec(compile(fragment,str(CHAPTER)+'#python-'+str(index),'exec'),{})
shell=re.findall(r'```bash\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(shell)==1
syntax=subprocess.run(['bash','-n'],input=shell[0],capture_output=True,text=True)
assert syntax.returncode==0
assert all(digest(ROOT/item['input_path'])==item['sha256']for item in inputs)
print(json.dumps(dict(Python_runtime=sys.version, 
    new_named_standard_library_cases=32,names=cases,native_Kotlin=native,actual_Java=java,
    complete_Python_main=main,complete_Python_chapter_fragments=2,
    shell='syntax checked; both Python commands executed separately',inputs=inputs,
    scope='Sequential ADT and algorithm checks with bounded independent oracles. Actual Python deque/Queue capacity and graceful shutdown, Java annotation and bounded offer contracts. No threaded fairness, broker ordering, kernel ring, hardware call-stack or benchmark execution.',
    cleanup='All Python/JVM/compiler children exit; unique temporary Java classes and Kotlin jars/snippet sources removed. Eight cached jars unchanged, no Gradle/global environment/service mutation.'),indent=2))
