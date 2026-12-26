"""Verify actual published rehearsal code, not a human or AI interview score."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=HERE.parent/'interview-prep/mock-interview-guide.md'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 helper=HERE/'check_interview_contracts_kotlin.py';source=HERE/'InterviewContracts.kt'
 inputs=[CHAPTER,helper,source,Path(__file__).resolve()]
 before={str(p.relative_to(ROOT)):digest(p)for p in inputs}
 spec=importlib.util.spec_from_file_location('mock_native_compiler',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 deps=m.CACHED_DEPENDENCIES;assert all(digest(d['dependency_path'])==d['sha256']for d in deps)
 snippets=re.findall(r'```kotlin\n(.*?)```',CHAPTER.read_text(),re.S)
 assert len(snippets)==2 and snippets[0]in source.read_text() and snippets[1].count('    check(')==5
 paths=[Path(d['dependency_path'])for d in deps]
 cp=os.pathsep.join(str(p)for p in paths if p.name in('kotlin-stdlib-2.4.21.jar','annotations-13.0.jar'))
 tool=['/usr/bin/java','-Xmx768m','-cp',os.pathsep.join(map(str,paths)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
 with tempfile.TemporaryDirectory(prefix='tech-mock-rehearsal-')as d:
  caller=Path(d)/'Rehearsal.kt';jar=Path(d)/'study.jar'
  caller.write_text('package mockstudy\nimport interviewstudy.twoSumIndices\n'+snippets[1])
  result=m.run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',jar,source,caller]);assert not result.stdout and not result.stderr
  stdout=m.run(['/usr/bin/java','-cp',str(jar)+os.pathsep+cp,'mockstudy.RehearsalKt'],20).stdout
  assert stdout=='Five constructed rehearsal checks passed\n'
 assert all(digest(ROOT/k)==v for k,v in before.items())and all(digest(d['dependency_path'])==d['sha256']for d in deps)
 assert sum([5,10,20,5,5])==45 and 45+15==60 and sum([5,10,20,10])==45 and sum([5,20,5])==30
 print(json.dumps({'actual_native_rehearsal_checks':5,'actual_stdout':stdout,'published_Kotlin_excerpts':2,'new_named_suites':0,'illustrative_budget_arithmetic':{'coding':45,'coding_plus_debrief':60,'design':45,'behavioral':30},'inputs':[{'input_path':k,'sha256':v}for k,v in before.items()],'immutable_dependencies':deps,'JVM_target':17,'compiler':m.run([*tool,'-version','-no-stdlib','-no-reflect']).stderr,'scope':'Two actual published code excerpts bind to the reused compiled function and generated caller. Five stated checks execute natively; arithmetic validates four constructed budgets, not a current employer schedule or interview success. No human interview, platform booking, AI grader or new named suite is claimed.','cleanup':'Owned compiler and runtime children exited; unique temporary outputs removed; cached jars and all inputs unchanged.'},indent=2))
if __name__=='__main__':main()
