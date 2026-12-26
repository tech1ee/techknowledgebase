"""Check the actual Kotlin study examples against independent bounded oracles.
Uses the existing, immutable local compiler cache; never downloads or starts Gradle.
"""
from pathlib import Path
import hashlib,importlib.util,itertools,json,os,re,subprocess,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=HERE.parent/'interview-prep/leetcode-roadmap.md'

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 helper=HERE/'check_interview_contracts_kotlin.py'
 spec=importlib.util.spec_from_file_location('cached_roadmap_compiler',helper)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 deps=m.CACHED_DEPENDENCIES
 paths=[Path(d['dependency_path'])for d in deps]
 assert all(digest(d['dependency_path'])==d['sha256']for d in deps)
 source=HERE/'RoadmapStudy.kt';common=HERE/'InterviewContracts.kt'
 inputs=[CHAPTER,source,common,helper,Path(__file__).resolve()]
 before={str(p.relative_to(ROOT)):digest(p)for p in inputs}
 snippets=re.findall(r'```kotlin\n(.*?)```',CHAPTER.read_text(),re.S)
 assert len(snippets)==4 and all(s in source.read_text()or s in common.read_text()for s in snippets)
 cp=os.pathsep.join(str(p)for p in paths if p.name in('kotlin-stdlib-2.4.21.jar','annotations-13.0.jar'))
 tool=['/usr/bin/java','-Xmx768m','-cp',os.pathsep.join(map(str,paths)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
 cases=[];expected=[];counts={}
 # Independent recognition by repeatedly deleting adjacent matched pairs.
 for size in range(6):
  for chars in itertools.product('()[]{}',repeat=size):
   text=''.join(chars);residue=text
   while True:
    reduced=residue.replace('()','').replace('[]','').replace('{}','')
    if reduced==residue:break
    residue=reduced
   cases.append('B:'+text);expected.append(str(not residue).lower())
 for text in ['([{}])','([)]','()[]{}','x','😀']:
  cases.append('B:'+text);expected.append(str(text in ['([{}])','()[]{}']).lower())
 counts['bracket_oracle_cases']=len(cases)
 start=len(cases)
 arrays=[a for n in range(6)for a in itertools.product(range(-2,3),repeat=n)]
 arrays +=[(0,0,0,0),(-1,-1,-1,2),(-2147483648,1,2147483647),(-2147483648,-2147483648,0),(2147483647,2147483647,2),(-1,0,1,2,-1,-4)]
 for a in arrays:
  triples=sorted({tuple(sorted(a[i]for i in positions))for positions in itertools.combinations(range(len(a)),3)if sum(a[i]for i in positions)==0})
  cases.append('T:'+','.join(map(str,a)));expected.append(';'.join(','.join(map(str,t))for t in triples))
 counts['three_sum_oracle_cases']=len(cases)-start
 start=len(cases)
 arrays=[a for n in range(8)for a in itertools.product(range(3),repeat=n)]
 arrays +=[(0,1,0,2,1,0,1,3,2,1,2,1),(2147483647,0,0,2147483647),(3,0,1,0,2)]
 for a in arrays:
  water=sum(min(max(a[:i+1]),max(a[i:]))-h for i,h in enumerate(a))
  cases.append('W:'+','.join(map(str,a)));expected.append(str(water))
 counts['water_oracle_cases']=len(cases)-start
 cases+=['P:-2147483648,-2147483648','P:3,-3','P:0,0'];expected+=['none','0,1','0,1'];counts['reused_wide_two_sum_cases']=3
 with tempfile.TemporaryDirectory(prefix='tech-roadmap-study-')as d:
  jar=Path(d)/'study.jar'
  result=m.run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',jar,source,common]);assert not result.stdout and not result.stderr
  casefile=Path(d)/'cases.txt';answerfile=Path(d)/'answers.txt'
  casefile.write_text('\n'.join(cases)+'\n')
  # File-backed batch IO avoids simultaneous pipe-buffer backpressure.
  with casefile.open() as input_stream, answerfile.open('w') as output_stream:
   subprocess.run(['/usr/bin/java','-cp',str(jar)+os.pathsep+cp,'roadmapstudy.RoadmapStudyKt'],stdin=input_stream,stdout=output_stream,stderr=subprocess.PIPE,text=True,timeout=60,check=True)
  actual=answerfile.read_text().splitlines();assert len(actual)==len(expected)
  for case,want,got in zip(cases,expected,actual):assert want==got,(case,want,got)
 assert all(digest(root_path:=ROOT/k)==v for k,v in before.items())
 assert all(digest(d['dependency_path'])==d['sha256']for d in deps)
 # Reader's numeric model and chronological tracker are separate checks.
 assert 3000**3==27_000_000_000 and 3000*2999*2998//6==4_495_501_000
 assert sum([9,5,6,7,7,11,15,3,7,9,13,6,12,11,8,6,8,7])==150
 assert sum([14,13,18,8,10,16,19,17])==115
 print(json.dumps({'bounded_native_oracle_cases':counts,'total_native_oracle_cases':len(cases),'published_Kotlin_excerpts':len(snippets),'new_named_suites':0,'inputs':[{'input_path':k,'sha256':v}for k,v in before.items()],'immutable_dependencies':deps,'compiler':m.run([*tool,'-version','-no-stdlib','-no-reflect']).stderr,'JVM_target':17,'scope':'Bounded exhaustive cases against independent reduction, index-combination and direct per-column oracles. Neither current platform constraints nor production runtime performance is inferred. Existing twoSumIndices is reused and separately regression-checked; no additional named-suite credit.','cleanup':'Owned JVM children exited and temporary outputs removed; all inputs and cached jars unchanged.'},indent=2))

if __name__=='__main__':main()
