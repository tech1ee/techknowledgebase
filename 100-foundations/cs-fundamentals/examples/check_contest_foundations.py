"""Native checks against independent bounded oracles; no timing benchmark or downloads."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,os,re,subprocess,tempfile,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=HERE.parent/'competitive/competitive-programming-overview.md'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def partition_oracle(a,k):
 if not a:return 0
 return min(max(sum(a[left:right])for left,right in zip((0,)+cuts,cuts+(len(a),)))for groups in range(1,min(k,len(a))+1)for cuts in itertools.combinations(range(1,len(a)),groups-1))
def main():
 helper=HERE/'check_interview_contracts_kotlin.py';source=HERE/'ContestFoundations.kt'
 spec=importlib.util.spec_from_file_location('contest_compiler',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 deps=m.CACHED_DEPENDENCIES;assert all(digest(d['dependency_path'])==d['sha256']for d in deps)
 inputs=[CHAPTER,helper,source,Path(__file__).resolve()];before={str(p.relative_to(ROOT)):digest(p)for p in inputs}
 snippets=re.findall(r'```kotlin\n(.*?)```',CHAPTER.read_text(),re.S)
 if '--native-only'not in sys.argv:assert len(snippets)==6 and all(s in source.read_text()for s in snippets)
 cases=[];want=[];counts={};queries=0
 arrays=[a for n in range(6)for a in itertools.product(range(-2,3),repeat=n)]+[(2147483647,1),(-2147483648,-1),(2147483647,-2147483648), (100,10000,100),(1000000000,1,500000000,1),(5,-2,7)]
 for a in arrays:
  coords=sorted(set(a));ranks=[sum(v<x for v in set(a))for x in a]
  cases.append('C:'+','.join(map(str,a)));want.append(','.join(map(str,ranks))+'|'+','.join(map(str,coords)))
 counts['compression_oracle_cases']=len(arrays)
 for a in arrays:
  p=[sum(a[:i])for i in range(len(a)+1)];sums=[sum(a[l:r])for l in range(len(a)+1)for r in range(l,len(a)+1)];queries+=len(sums)
  cases.append('S:'+','.join(map(str,a)));want.append(','.join(map(str,p))+'|'+','.join(map(str,sums)))
 counts['prefix_oracle_cases']=len(arrays);counts['actual_range_query_comparisons']=queries
 begin=len(cases)
 for n in range(6):
  for a in itertools.product(range(4),repeat=n):
   for k in range(1,max(1,n+1)+1):
    cases.append('G:'+str(k)+'|'+','.join(map(str,a)));want.append(str(partition_oracle(a,k)))
 for a,k in [((7,2,5,10,8),2),((2147483647,2147483647),1),((2147483647,0,2147483647),2)]:
  cases.append('G:'+str(k)+'|'+','.join(map(str,a)));want.append(str(partition_oracle(a,k)))
 counts['contiguous_partition_oracle_cases']=len(cases)-begin
 begin=len(cases)
 bounds=[(0,h,t)for h in range(16)for t in range(18)]+[(0,9223372036854775807,9223372036854775807),(0,9223372036854775807,0),(9223372036854775807,9223372036854775807,9223372036854775807)]
 for l,h,t in bounds:
  cases.append('F:'+','.join(map(str,[l,h,t])));want.append('none'if t>h else str(max(l,t)))
 counts['first_feasible_oracle_cases']=len(cases)-begin
 caller='''package contestcheck
import conteststudy.*
import java.io.StringReader
import java.io.StringWriter
fun main() {
    var rejected = 0
    for (bad in listOf("", "1 1 0", "-1", "1001", "1 -1 0", "1 200001 0", "0 extra", "1 0 1 0 1", "1 1 1 7 1 0", "1 1 1 7 -1 0", "1 1 0 2147483648", "1 1 0 oops", "2 100000 0 " + "0 ".repeat(100000) + "100001 0")) {
        try { solveRanges(StringReader(bad), StringWriter()); error("Expected invalid-input rejection") }
        catch (e: IllegalArgumentException) { rejected++ }
        catch (e: IllegalStateException) { check(e.message == "Missing integer"); rejected++ }
    }
    check(rejected == 13)
    val sample = "2\\n3 2\\n1 2 3\\n0 3\\n1 2\\n2 1\\n2147483647 1\\n0 2\\n"
    val sampleOut = StringWriter(); solveRanges(StringReader(sample), sampleOut)
    check(sampleOut.toString() == "6\\n2\\n2147483648\\n")
    val mixedOut = StringWriter(); solveRanges(StringReader(" 2\\t3\\r\\n2\\n1\\t2 3\\u000c0 3\\n1 2\\n2 1 2147483647 1 0 2  "), mixedOut)
    check(mixedOut.toString() == sampleOut.toString())
    val empty = StringWriter(); solveRanges(StringReader("0"), empty); check(empty.toString().isEmpty())
    val edge = StringWriter(); solveRanges(StringReader("1 0 200000 " + "0 0 ".repeat(200000)), edge)
    check(edge.toString() == "0\\n".repeat(200000))
    var badSearch = false
    try { firstFeasible(-1, 0) { true } } catch (_: IllegalArgumentException) { badSearch = true }
    check(badSearch)
    var badJobs = false
    try { minimumLargestGroupLoad(intArrayOf(8,-3), 1) } catch (_: IllegalArgumentException) { badJobs = true }
    check(badJobs)
    var badGroups = false
    try { minimumLargestGroupLoad(intArrayOf(), 0) } catch (_: IllegalArgumentException) { badGroups = true }
    check(badGroups)
    for (line in System.`in`.bufferedReader().lineSequence()) {
        val kind = line.substringBefore(':'); val payload = line.substringAfter(':')
        val tail = if (kind == "G") payload.substringAfter('|') else payload
        val a = if (kind == "F" || tail.isEmpty()) intArrayOf() else tail.split(',').map { it.toInt() }.toIntArray()
        val original = a.copyOf()
        val answer = when(kind) {
            "C" -> compress(a).let { it.ranks.joinToString(",") + "|" + it.coordinates.joinToString(",") }
            "S" -> prefixSums(a).let { p -> p.joinToString(",") + "|" + (0..a.size).flatMap { l -> (l..a.size).map { r -> rangeSum(p,l,r) } }.joinToString(",") }
            "G" -> minimumLargestGroupLoad(a, payload.substringBefore('|').toInt()).toString()
            "F" -> { val b = payload.split(',').map { it.toLong() }; var calls=0
                val answer = firstFeasible(b[0],b[1]) { calls++; it >= b[2] }
                check(calls <= 64); answer?.toString() ?: "none" }
            else -> error("Unknown fixture")
        }
        check(a.contentEquals(original))
        println(answer)
    }
}
'''
 paths=[Path(d['dependency_path'])for d in deps];cp=os.pathsep.join(str(p)for p in paths if p.name in('kotlin-stdlib-2.4.21.jar','annotations-13.0.jar'));tool=['/usr/bin/java','-Xmx768m','-cp',os.pathsep.join(map(str,paths)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
 with tempfile.TemporaryDirectory(prefix='tech-contest-foundations-')as d:
  d=Path(d);src=d/'Cases.kt';jar=d/'study.jar';src.write_text(caller)
  result=m.run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',jar,source,src]);assert not result.stdout and not result.stderr
  f=d/'input.txt';answers=d/'answers.txt';f.write_text('\n'.join(cases)+'\n')
  with f.open()as inf,answers.open('w')as outf:subprocess.run(['/usr/bin/java','-cp',str(jar)+os.pathsep+cp,'contestcheck.CasesKt'],stdin=inf,stdout=outf,stderr=subprocess.PIPE,text=True,check=True,timeout=60)
  got=answers.read_text().splitlines();assert len(got)==len(want),(len(got),len(want))
  for c,w,g in zip(cases,want,got):assert w==g,(c,w,g)
 assert all(digest(ROOT/k)==v for k,v in before.items())and all(digest(d['dependency_path'])==d['sha256']for d in deps)
 print(json.dumps({'native_oracle_cases':counts,'total_native_batch_cases':len(cases),'native_fixed_conditions':{'malformed_input_rejections':13,'sample_whitespace_empty_and_exact_work_boundary':4,'invalid_search_negative_jobs_and_nonpositive_group_count':3},'published_Kotlin_excerpts':len(snippets),'new_named_suites':0,'inputs':[{'input_path':k,'sha256':v}for k,v in before.items()],'immutable_dependencies':deps,'compiler':m.run([*tool,'-version','-no-stdlib','-no-reflect']).stderr,'JVM_target':17,'scope':'Independent direct sums, order/rank definitions and all contiguous-cut partitions validate bounded native outputs. Native fixed cases validate actual token parsing and stated work cap. No live judge submission, syscall/throughput benchmark, memory-availability guarantee or new named suite.','cleanup':'File-backed batch IO avoids bulk pipe pressure. Owned processes exit; unique temporary outputs removed and all inputs/jars unchanged.'},indent=2))
if __name__=='__main__':main()
