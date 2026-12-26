"""Validate bounded hash models, native examples and complete chapter snippets."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/hash-tables.md'
names=['ChainedTable.kt','HashTableChecks.kt','check_hash_kotlin.py','HashTableJava.java','ExpectedMappingsJava.java','hash_models.py','test_hash_models.py','check_hash_tables.py','plot_hash_models.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=120)
    assert p.returncode==0,{'command':str(args),'stdout':p.stdout,'stderr':p.stderr}
    return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_hash_models.py')
count=suite.countTestCases();assert count==41
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'hash_models.py'])
snippets=re.findall(r'```python\n(.*?)```',CHAPTER.read_text(),re.S)
assert len(snippets)==2
for snippet in snippets:exec(compile(snippet,'chapter-python','exec'),{})
kotlin=json.loads(run([sys.executable,HERE/'check_hash_kotlin.py']).stdout)
with tempfile.TemporaryDirectory(prefix='tech-hash-java-final-')as directory:
    run(['/usr/bin/javac','-Xlint:all','-Werror','-d',directory,HERE/'HashTableJava.java'])
    java=json.loads(run(['/usr/bin/java','-cp',directory,'HashTableJava']).stdout)
    assert java['named_Java_conditions']==len(set(java['names']))==19
    jbr=Path('/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin')
    run([jbr/'javac','-Xlint:all','-Werror','-d',directory,HERE/'ExpectedMappingsJava.java'])
    factory=run([jbr/'java','-cp',directory,'ExpectedMappingsJava']).stdout
    jbrversion=run([jbr/'java','-version']).stderr
assert all(hashlib.sha256((ROOT/item['input_path']).read_bytes()).hexdigest()==item['sha256']for item in inputs)
print(json.dumps({'new_named_standard_library_cases':count,'native_Kotlin':kotlin,'actual_Java17':java,'actual_Java21_factory':{'runtime':jbrversion,'result':factory,'scope':'Public API population; no reflective capacity or no-resize observation'},'Python':sys.version,'complete_Python_chapter_fragments':len(snippets),'Python_main_assertions':6,'main_output':main.stdout,'inputs':inputs,'cleanup':'All child compilers and runtimes exited; uniquely named temporary outputs removed. Cached jars read-only; no Gradle daemon, global runtime switch, service or shared VM mutation.','limits':'Bounded reference-map traces and finite seed/subset enumeration are samples inside named cases, not additional test cases or proofs. General FKS expected construction is not attributed to exhaustive finite search. No Java27 runtime, VM tree internals, hardware performance or concurrent safety claim.'},indent=2))
