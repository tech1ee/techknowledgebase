"""Cached-only JVM17 verification for the complete interview study program.
No Gradle task, daemon, download or global Java setting change.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CHAPTER=HERE.parent/'interview-prep/common-mistakes.md'
GRADLE_CACHE = Path.home() / ".gradle/caches/modules-2/files-2.1"
CACHED_DEPENDENCIES = [
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-build-tools-api/2.4.21/f5fd68c20ba38519b91ab2411b004a1730453d6f/kotlin-build-tools-api-2.4.21.jar"), "sha256": "c5cd6a49bd072b529ae10809111c16a7aa0f92147e95d288354017fd65799461"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-compiler-embeddable/2.4.21/3cd9c37c505fb9879e03ebeaf91d9c9500ab6eca/kotlin-compiler-embeddable-2.4.21.jar"), "sha256": "ef19419c765e7ac8404465fa026ca8fc4dbb8a822de0fc79aa53c8dce29f1d02"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-daemon-embeddable/2.4.21/5d9b0394b3ff65cd3dd33c6c31a2956b1d59885a/kotlin-daemon-embeddable-2.4.21.jar"), "sha256": "7b3ef24674e5bcffcadfc4e43202ea314194939ecbcdd90a4770b2f1b04e0d07"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-reflect/1.6.10/1cbe9c92c12a94eea200d23c2bbaedaf3daf5132/kotlin-reflect-1.6.10.jar"), "sha256": "3277ac102ae17aad10a55abec75ff5696c8d109790396434b496e75087854203"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-script-runtime/2.4.21/abc7ff9f7e229cb6bdfadad81e93c871e6cdde41/kotlin-script-runtime-2.4.21.jar"), "sha256": "a658cf5902a1525a06c264a5e42b437e97a6679ddeef8ca641246f270cf6a013"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlin/kotlin-stdlib/2.4.21/c343e135bd1e7dd94b7ed76b4159068d888d09db/kotlin-stdlib-2.4.21.jar"), "sha256": "bd8250210584cb659847dce9cda660f8e9906e5def7fbebcea93dc6dcb6a88a3"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.8.0/ac1dc37a30a93150b704022f8d895ee1bd3a36b3/kotlinx-coroutines-core-jvm-1.8.0.jar"), "sha256": "9860906a1937490bf5f3b06d2f0e10ef451e65b95b269f22daf68a3d1f5065c5"},
    {"dependency_path": str(GRADLE_CACHE / "org.jetbrains/annotations/13.0/919f0dfe192fb4e063e7dacadee7f8bb9a2672a9/annotations-13.0.jar"), "sha256": "ace2a10dc8e2d5fd34925ecac03e4988b2c0f851650c94b8cef49ba1bd111478"},
]

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def run(args,timeout=90):
 result=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=timeout)
 if result.returncode:raise AssertionError({'stdout':result.stdout,'stderr':result.stderr})
 return result

def main():
 paths=[Path(d['dependency_path'])for d in CACHED_DEPENDENCIES]
 assert len(paths)==8 and all(digest(d['dependency_path'])==d['sha256']for d in CACHED_DEPENDENCIES)
 source=HERE/'InterviewContracts.kt';before=digest(source);chapter_hash=digest(CHAPTER)
 snippets=re.findall(r'```kotlin\n(.*?)```',CHAPTER.read_text(),re.S)
 assert len(snippets)==6 and all(s in source.read_text()for s in snippets)
 cp=os.pathsep.join(str(p)for p in paths if p.name in('kotlin-stdlib-2.4.21.jar','annotations-13.0.jar'))
 tool=['/usr/bin/java','-Xmx768m','-cp',os.pathsep.join(map(str,paths)),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
 version=run([*tool,'-version','-no-stdlib','-no-reflect'])
 with tempfile.TemporaryDirectory(prefix='tech-interview-contracts-')as directory:
  output=Path(directory)/'study.jar'
  result=run([*tool,'-Werror','-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp,'-d',output,source]);assert not result.stdout and not result.stderr
  actual=json.loads(run(['/usr/bin/java','-cp',str(output)+os.pathsep+cp,'interviewstudy.InterviewContractsKt'],20).stdout)
 assert actual['native_study_conditions']==len(re.findall(r'^    verify\(',source.read_text(),re.M))==49
 assert before==digest(source) and chapter_hash==digest(CHAPTER)
 assert all(digest(d['dependency_path'])==d['sha256']for d in CACHED_DEPENDENCIES)
 inputs=[source,Path(__file__).resolve()]
 print(json.dumps({'actual':actual,'compiler':version.stdout+version.stderr,'Java_runtime':run(['/usr/bin/java','-version']).stderr,'JVM_target':17,'published_Kotlin_excerpts':len(snippets),'chapter_sha256':chapter_hash,'inputs':[{'input_path':str(p.relative_to(ROOT)),'sha256':digest(p)}for p in inputs],'immutable_dependencies':CACHED_DEPENDENCIES,'new_named_suites':0,'scope':'Six actual published excerpts are exact substrings of the complete compiled study file.49 native contract conditions are separate from all existing algorithm suites; no new named Python suite credit.','cleanup':'Owned compiler/runtime children exited; unique temporary outputs removed; cached jars unchanged.'},indent=2))

if __name__=='__main__':main()
