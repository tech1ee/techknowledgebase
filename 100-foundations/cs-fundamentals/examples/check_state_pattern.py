"""Compile and run verbatim state-machine snippets with a cached Kotlin toolchain."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
MODULE=ROOT/'100-foundations/programming/02-design-patterns/StateExamples.kt'
ARTICLE=ROOT/'100-foundations/programming/02-design-patterns/state-pattern.md'
HELPER=ROOT/'100-foundations/cs-foundations/03-concurrency/examples/check_kotlin_concurrency.py'
spec=importlib.util.spec_from_file_location('existing_kotlin_toolchain',HELPER);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=60)

def main():
 version='2.4.21';compiler=helper.jar('org.jetbrains.kotlin','kotlin-compiler-embeddable',version)
 poms=list(compiler.parent.parent.glob(f'*/kotlin-compiler-embeddable-{version}.pom'));assert len(poms)==1
 ns={'m':'http://maven.apache.org/POM/4.0.0'};deps=[]
 for dep in ET.parse(poms[0]).getroot().findall('m:dependencies/m:dependency',ns):deps.append(helper.jar(*[dep.find(f'm:{field}',ns).text for field in ('groupId','artifactId','version')]))
 annotations=helper.jar('org.jetbrains','annotations','13.0');stdlib=helper.jar('org.jetbrains.kotlin','kotlin-stdlib',version);compiler_jars=[compiler,*deps,annotations];runtime_jars=[stdlib,annotations];all_jars=sorted(set(compiler_jars+runtime_jars));before={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in all_jars}
 article=ARTICLE.read_text();module=MODULE.read_text();snippets=re.findall(r'```kotlin\n(.*?)\n```',article,re.S);matches=[i+1 for i,s in enumerate(snippets) if s in module];assert len(snippets)==4 and matches==[1,2,3,4],(len(snippets),matches)
 cmd=['java','-cp',os.pathsep.join(map(str,compiler_jars)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler'];ver=run(cmd+['-version','-no-stdlib','-no-reflect']);ver.check_returncode()
 with tempfile.TemporaryDirectory(prefix='tech-state-') as d:
  out=Path(d)/'state.jar';cp=os.pathsep.join(map(str,runtime_jars));c=run(cmd+['-no-stdlib','-no-reflect','-Werror','-jvm-target','17','-classpath',cp,str(MODULE),'-d',str(out)]);c.check_returncode();x=run(['java','-cp',os.pathsep.join([str(out),cp]),'StateExamplesKt']);x.check_returncode();assert x.stdout.strip()=='Document workflow transition checks passed',x.stdout
 after={str(y):hashlib.sha256(y.read_bytes()).hexdigest() for y in all_jars};assert before==after
 print(json.dumps({'compiler':(ver.stdout+ver.stderr).strip(),'runtime':run(['java','-version']).stderr.strip().splitlines()[0],'target':17,'warnings_as_errors':True,'published_kotlin_excerpts':len(snippets),'verbatim_companion_excerpt_numbers':matches,'accepted_and_rejected_transition_assertions':7,'runtime_stdout':x.stdout.strip(),'build_diagnostics':c.stdout+c.stderr,'dependency_hashes_unchanged':True,'dependencies':[{'path':p,'sha256':h} for p,h in before.items()],'limits':'Checks the finite document state/event model and seven accepted/rejected in-memory transition cases. No persistence, concurrent transition race, authorization, transactional outbox, UI/Android runtime, statechart, database or production workflow is tested.','cleanup':'Temporary compiler output removed; existing jars read-only with hashes unchanged. No Gradle, daemon, network resolution or cache write.'},indent=2))

if __name__=='__main__':main()
