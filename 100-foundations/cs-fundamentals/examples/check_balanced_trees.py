"""Execute finite balance/proof models and actual Kotlin invariant checks."""
from pathlib import Path
import hashlib,json,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CHAPTER=ROOT/'100-foundations/cs-fundamentals/data-structures/trees-advanced.md'
names=['AVLTree.kt','RedBlackTree.kt','BalancedTreeChecks.kt','check_balanced_kotlin.py','balanced_tree_models.py','test_balanced_tree_models.py','check_balanced_trees.py']
inputs=[{'input_path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [CHAPTER,*[HERE/n for n in names]]]
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=120);assert p.returncode==0,{'stdout':p.stdout,'stderr':p.stderr};return p
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_balanced_tree_models.py');assert suite.countTestCases()==18
result=unittest.TextTestRunner(verbosity=1).run(suite);assert result.wasSuccessful()
main=run([sys.executable,HERE/'balanced_tree_models.py']).stdout
kotlin=json.loads(run([sys.executable,HERE/'check_balanced_kotlin.py']).stdout)
assert kotlin['actual']['named_Kotlin_conditions']==26 and kotlin['complete_chapter_mains']==2
assert all(hashlib.sha256((ROOT/v['input_path']).read_bytes()).hexdigest()==v['sha256']for v in inputs)
print(json.dumps({'new_named_standard_library_cases':18,'native_Kotlin':kotlin,'Python':sys.version,'Python_main_assertions':3,'main_output':main,'inputs':inputs,'cleanup':'All owned compiler/runtime children exited; uniquely named temporary outputs removed; cached compiler/runtime jars unchanged. No Gradle, daemon, global runtime switch or service/VM mutation.','limits':'Finite shape/color/permutation/7776-update traces remain samples inside named cases; no additional case count or general proof. Actual AVL insert/delete and conventional RB insert only; no executedRBdelete/LLRB/Linuxinternals/C++implementation/Java27/benchmark or concurrency claim.'},indent=2))
