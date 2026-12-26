"""Independent bounded reference checks of actual Kotlin classification examples."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,os,random,re,subprocess,tempfile,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=HERE.parent/'competitive/problem-classification.md'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def lis_oracle(a):
 best=0
 for mask in range(1<<len(a)):
  candidate=[a[i]for i in range(len(a))if mask>>i&1]
  if all(x<y for x,y in zip(candidate,candidate[1:])):best=max(best,len(candidate))
 return best
def tour_oracle(a):
 n=len(a)
 if n<=1:return 0
 return min(sum(a[x][y]for x,y in zip((0,)+p,p+(0,)))for p in itertools.permutations(range(1,n)))
def main():
 helper=HERE/'check_interview_contracts_kotlin.py';source=HERE/'ClassificationStudy.kt'
 spec=importlib.util.spec_from_file_location('classification_compiler',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 deps=m.CACHED_DEPENDENCIES;assert all(digest(d['dependency_path'])==d['sha256']for d in deps)
 inputs=[CHAPTER,helper,source,Path(__file__).resolve()];before={str(p.relative_to(ROOT)):digest(p)for p in inputs}
 snippets=re.findall(r'```kotlin\n(.*?)```',CHAPTER.read_text(),re.S)
 if '--native-only'not in sys.argv:assert len(snippets)==4 and all(s in source.read_text()for s in snippets)
 cases=[];want=[];counts={}
 for n in range(7):
  for a in itertools.product(range(-2,3),repeat=n):cases.append('L:'+','.join(map(str,a)));want.append(str(lis_oracle(a)))
 counts['strict_LIS_subsequence_oracle_cases']=len(cases)
 begin=len(cases)
 matrices=[[],[[9]]]
 for n,alphabet in [(2,range(3)),(3,range(-1,2)),(4,range(2))]:
  edges=[(i,j)for i in range(n)for j in range(n)if i!=j]
  for weights in itertools.product(alphabet,repeat=len(edges)):
   a=[[0]*n for _ in range(n)]
   for (i,j),w in zip(edges,weights):a[i][j]=w
   matrices.append(a)
 rng=random.Random(20261101)
 for n in [5,6]:
  for _ in range(70):matrices.append([[0 if i==j else rng.choice([-2147483648,-7,0,9,2147483647])for j in range(n)]for i in range(n)])
 matrices += [[[0,600000000],[600000000,0]],[[0,2147483647],[2147483647,0]],[[0,-2147483648],[-2147483648,0]]]
 for a in matrices:
  cases.append('T:'+str(len(a))+'|'+','.join(str(x)for row in a for x in row));want.append(str(tour_oracle(a)))
 counts['Hamiltonian_tour_permutation_oracle_cases']=len(cases)-begin
 begin=len(cases)
 for n in range(7):
  for a in itertools.product(range(-1,2),repeat=n):
   sums=[sum(a[i]for i in range(n)if mask>>i&1)for mask in range(1<<n)]
   for target in range(-4,5):cases.append('M:'+str(target)+'|'+','.join(map(str,a)));want.append(str(sums.count(target)))
 for a,target in [((1,2,3,2),5),((2147483647,-2147483648),-1),((2147483647,2147483647),4294967294),((),9223372036854775807),((),-9223372036854775808)]:
  expected=sum(sum(a[i]for i in range(len(a))if mask>>i&1)==target for mask in range(1<<len(a)))
  cases.append('M:'+str(target)+'|'+','.join(map(str,a)));want.append(str(expected))
 counts['subset_count_exhaustive_oracle_cases']=len(cases)-begin
 cases.append('M:0|'+','.join(['0']*40));want.append(str(1<<40));counts['forty_zero_combinatorial_cases']=1
 # Concrete counterexamples to overbroad classification shortcuts.
 counterexamples={}
 a=[1,2,3];counterexamples['overlapping_sum_double_counts']=sum(a[:2])+sum(a[1:])!=sum(a)
 counterexamples['overlapping_min_is_idempotent']=min(min(a[:2]),min(a[1:]))==min(a)
 graph={0:[1,2],1:[0,2],2:[0,1],3:[]};seen={0};pending=[0]
 while pending:
  for v in graph[pending.pop()]:
   if v not in seen:seen.add(v);pending.append(v)
 counterexamples['n_minus_one_edges_not_tree']=sum(map(len,graph.values()))//2==len(graph)-1 and len(seen)<len(graph)
 counterexamples['zero_cycle_has_no_topological_order']=all(any(order.index(u)>=order.index(v)for u,v in [(0,1),(1,0)])for order in itertools.permutations([0,1]))
 counterexamples['fewest_edges_not_weighted_cost']=10>1+1
 counterexamples['greedy_coin_count_can_lose']=len([4,1,1])>len([3,3])and sum([4,1,1])==sum([3,3])==6
 counterexamples['subsequence_not_substring']='ac'not in'abc'and'abc'.index('a')<'abc'.index('c')
 counterexamples['large_value_has_short_encoding']=(10**18).bit_length()==60
 assert all(counterexamples.values())
 caller='''package classificationcheck
import classificationstudy.*
fun main() {
    var rejected = 0
    try { minimumTour(Array(17) { IntArray(17) }); error("expected limit rejection") }
    catch(e: IllegalArgumentException) { rejected++ }
    try { minimumTour(arrayOf(intArrayOf(0,1))); error("expected shape rejection") }
    catch(e: IllegalArgumentException) { rejected++ }
    try { countTargetSubsets(IntArray(41),0); error("expected limit rejection") }
    catch(e: IllegalArgumentException) { rejected++ }
    check(rejected == 3)
    check(minimumTour(Array(16) { IntArray(16) }) == 0L)
    for (line in System.`in`.bufferedReader().lineSequence()) {
        val kind = line.substringBefore(':'); val payload = line.substringAfter(':')
        val raw = if(kind == "L") payload else payload.substringAfter('|')
        val a = if(raw.isEmpty()) intArrayOf() else raw.split(',').map { it.toInt() }.toIntArray()
        val before = a.copyOf()
        val answer = when(kind) {
            "L" -> lisLength(a).toString()
            "T" -> { val n=payload.substringBefore('|').toInt(); minimumTour(Array(n) { i -> IntArray(n) { j -> a[i*n+j] } }).toString() }
            "M" -> countTargetSubsets(a,payload.substringBefore('|').toLong()).toString()
            else -> error("Unknown fixture")
        }
        check(a.contentEquals(before));println(answer)
    }
}
'''
 paths=[Path(d['dependency_path'])for d in deps];cp=os.pathsep.join(str(p)for p in paths if p.name in('kotlin-stdlib-2.4.21.jar','annotations-13.0.jar'));tool=['/usr/bin/java','-Xmx768m','-cp',os.pathsep.join(map(str,paths)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
 with tempfile.TemporaryDirectory(prefix='tech-classification-study-')as d:
  d=Path(d);src=d/'Cases.kt';jar=d/'study.jar';src.write_text(caller)
  result=m.run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',jar,source,src]);assert not result.stdout and not result.stderr
  f=d/'input.txt';answerfile=d/'answers.txt';f.write_text('\n'.join(cases)+'\n')
  with f.open()as inf,answerfile.open('w')as outf:subprocess.run(['/usr/bin/java','-cp',str(jar)+os.pathsep+cp,'classificationcheck.CasesKt'],stdin=inf,stdout=outf,stderr=subprocess.PIPE,text=True,check=True,timeout=60)
  actual=answerfile.read_text().splitlines();assert len(actual)==len(want)
  for c,w,g in zip(cases,want,actual):assert w==g,(c,w,g)
  stdout=m.run(['/usr/bin/java','-cp',str(jar)+os.pathsep+cp,'classificationstudy.ClassificationStudyKt'],20).stdout;assert stdout=='Six classification examples passed\n'
 assert all(digest(ROOT/k)==v for k,v in before.items())and all(digest(d['dependency_path'])==d['sha256']for d in deps)
 print(json.dumps({'native_oracle_cases':counts,'total_native_batch_cases':len(cases),'native_fixed_conditions':{'invalid_shape_and_resource_rejections':3,'sixteen_vertex_zero_tour':1,'published_main_checks':6},'derived_counterexamples':counterexamples,'published_Kotlin_excerpts':len(snippets),'new_named_suites':0,'inputs':[{'input_path':k,'sha256':v}for k,v in before.items()],'immutable_dependencies':deps,'compiler':m.run([*tool,'-version','-no-stdlib','-no-reflect']).stderr,'JVM_target':17,'scope':'Actual Kotlin results checked against enumerated subsequences,all visit-order permutations and all index subsets on bounded inputs. Forty-zero count and n16zero tour are separate analytic boundary cases. Eight concrete logical/numeric counterexamples are separate from native cases and named suites. No complete platform dataset,live judge,NP lower-bound experiment or throughput benchmark.','cleanup':'File-backed batch IO;owned JVM children exited;temporary outputs removed;all inputs/jars unchanged.'},indent=2))
if __name__=='__main__':main()
