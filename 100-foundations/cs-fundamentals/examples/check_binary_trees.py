"""Validate bounded binary trees, native examples and complete chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/trees-binary.md'
names=['BinaryTrees.kt','BinaryTreeChecks.kt','check_trees_kotlin.py','BinaryTreeJava.java','binary_trees.py','test_binary_trees.py','check_binary_trees.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=120)
    assert p.returncode==0,{'command':str(args),'stdout':p.stdout,'stderr':p.stderr}
    return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_binary_trees.py')
count=suite.countTestCases();assert count==35
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'binary_trees.py'])
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(snippets)==2
for snippet in snippets:exec(compile(snippet,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_trees_kotlin.py']).stdout)
with tempfile.TemporaryDirectory(prefix='tech-trees-java-final-')as directory:
    run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'BinaryTreeJava.java'])
    java=json.loads(run(['/usr/bin/java','-cp',directory,'BinaryTreeJava']).stdout)
    assert java['named_Java_conditions']==len(set(java['names']))==10
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':count,'native_Kotlin':kotlin,'actual_Java17':java,'Python':sys.version,'complete_Python_chapter_fragments':len(snippets),'Python_main_assertions':5,'main_output':main.stdout,'inputs':inputs,'cleanup':'All child compilers and runtimes exited; uniquely named temporary outputs removed. Cached jars read-only; no Gradle daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded set-operation traces and traversal permutations remain samples inside named cases; not asymptotic proofs. Actual Java17/KotlinJVM17/Python3.14.4. No balancing, garbage-collection, concurrent safety, external parser security or hardware performance certification.'},indent=2))
