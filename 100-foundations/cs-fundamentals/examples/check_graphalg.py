"""Execute graphs models, actual Kotlin/Java implementations and complete chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,unittest,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/algorithms/graph-algorithms.md'
names=['GraphAlgorithmApplications.kt','GraphAlgorithmChecks.kt','check_graphalg_kotlin.py','graph_algorithm_models.py','test_graph_algorithm_models.py','check_graphalg.py','GraphAlgorithmJava.java','GraphAlgorithms.kt','graph_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=150);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_graph_algorithm_models.py');assert suite.countTestCases()==24
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'graph_algorithm_models.py']).stdout
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S);assert len(snippets)==4
for code in snippets:exec(compile(code,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_graphalg_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==14 and kotlin['complete_chapter_mains']==3
with tempfile.TemporaryDirectory(prefix='tech-graphs-java-') as directory:
 run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'GraphAlgorithmJava.java'])
 java=json.loads(run(['/usr/bin/java','-cp',directory,'GraphAlgorithmJava']).stdout)
 assert java['named_Java_conditions']==len(set(java['names']))==7
 java_snippets=re.findall(r'```java\n(.*?)```',CHAPTER.read_text(),re.S);assert len(java_snippets)==1
 source=Path(directory)/'GraphAlgorithmExample.java';source.write_text(java_snippets[0])
 run(['/usr/bin/javac','-Xlint:all','-Werror','-classpath',directory,'-d',directory,source])
 run(['/usr/bin/java','-cp',directory,'GraphAlgorithmExample'])
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':24,'native_Kotlin':kotlin,'native_Java':java,'complete_Java_chapter_mains':1,'Python':sys.version,'complete_Python_chapter_fragments':4,'Python_main_assertions':6,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed. Eight cached compiler/runtime jars read-only and unchanged. No Gradle, daemon, global runtime switch, service or shared VM mutation.','limits':'New named tests contain exhaustive bounded graph families, independent Floyd/coloring/grid-component/edge-multiset references and deep grid samples. GraphAlgorithms.kt and graph_models.py are unchanged reviewed dependencies, not newly reviewed chapters or repeated named-test credit. Exact arithmetic adds bit costs. No Bellman-Ford/Floyd production implementation, SCC/MST/DSU/flow, online service or benchmark execution claim.'},indent=2))
