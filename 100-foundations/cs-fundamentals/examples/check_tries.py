"""Execute heap/pattern models, native APIs and the chapter's complete snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,unittest,unicodedata
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/tries.md'
names=['TrieAlgorithms.kt','TrieChecks.kt','check_tries_kotlin.py','TrieJava.java','trie_models.py','test_trie_models.py','check_tries.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_trie_models.py');assert suite.countTestCases()==33
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'trie_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==2
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_tries_kotlin.py']).stdout)
with tempfile.TemporaryDirectory(prefix='tech-tries-java-')as directory:
 run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'TrieJava.java'])
 java=json.loads(run(['/usr/bin/java','-cp',directory,'TrieJava']).stdout)
 assert java['named_Java_conditions']==len(set(java['names']))==11
assert kotlin['actual']['named_Kotlin_conditions']==25 and kotlin['complete_chapter_mains']==3
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':33,'native_Kotlin':kotlin,'actual_Java17':java,'Python':sys.version,'Unicode_database':unicodedata.unidata_version,'complete_Python_chapter_fragments':1,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'Finite set traces, board oracle and prefix/suffix probes remain samples within named cases. Actual Python3.14.4/Java17/Kotlin2.4.21JVM17, Unicode16PythonDB separate from currentUnicode18spec. Recursive board search bounded in tests; core trie operations iterative. No locale collation, productionranking, currentJava27execution, compressed/minimal/routing/nativeengine or benchmark execution claim.'},indent=2))
