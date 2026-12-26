"""Variance contracts and exact Kotlin/Java refusals using existing jars."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / '03-concurrency' / 'examples'))
from check_kotlin_concurrency import jar

def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=45)

def main():
    version = '2.4.21'
    compiler = jar('org.jetbrains.kotlin', 'kotlin-compiler-embeddable', version)
    pom = ET.parse(list(compiler.parent.parent.glob('*/kotlin-compiler-embeddable-'+version+'.pom'))[0]).getroot()
    ns = {'m':'http://maven.apache.org/POM/4.0.0'}
    dependencies = [jar(*(d.find('m:'+field, ns).text for field in ('groupId','artifactId','version')))
                    for d in pom.findall('m:dependencies/m:dependency', ns)]
    annotations = jar('org.jetbrains', 'annotations', '13.0')
    stdlib = jar('org.jetbrains.kotlin', 'kotlin-stdlib', version)
    jars = set([compiler, *dependencies, annotations, stdlib])
    before = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in jars}
    tool = ['java','-cp',os.pathsep.join(map(str,[compiler,*dependencies,annotations])),
            'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler']
    info = run(tool+['-version','-no-stdlib','-no-reflect']); info.check_returncode()
    expected = {'covariant_input.kt':'TYPE_VARIANCE_CONFLICT_ERROR','contravariant_output.kt':'TYPE_VARIANCE_CONFLICT_ERROR',
                'invariant_list.kt':'INITIALIZER_TYPE_MISMATCH','source_direction.kt':'INITIALIZER_TYPE_MISMATCH',
                'sink_direction.kt':'INITIALIZER_TYPE_MISMATCH','function_direction.kt':'INITIALIZER_TYPE_MISMATCH',
                'nested_invariant.kt':'TYPE_VARIANCE_CONFLICT_ERROR','projected_write.kt':'MEMBER_PROJECTED_OUT'}
    rejected = []
    with tempfile.TemporaryDirectory(prefix='tech-variance-') as folder:
        folder = Path(folder)
        compiled_java = run(['javac','--release','17','-Xlint:all','-Werror','-d',str(folder),str(HERE/'VarianceJava.java')]); compiled_java.check_returncode()
        java = run(['java','-cp',str(folder),'VarianceJava']); java.check_returncode(); java_checks = json.loads(java.stdout)
        java_rejected = []
        for name, token in {'ExtendsWrite.java':'compiler.err.cant.apply.symbols','SuperRead.java':'compiler.err.prob.found.req'}.items():
            failure = run(['javac','--release','17','-XDrawDiagnostics','-d',str(folder),str(HERE/'variance-rejections'/name)])
            assert failure.returncode != 0
            assert token in failure.stderr, (name, token, failure.stderr)
            java_rejected.append({'source':name,'exit':failure.returncode,'diagnostic':failure.stderr})
        cp = os.pathsep.join(map(str,[stdlib,annotations,folder]))
        common = ['-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp]
        output = folder/'contracts.jar'
        compiled = run(tool+common+['-Werror',str(HERE/'VarianceContracts.kt'),'-d',str(output)]); compiled.check_returncode()
        p = run(['java','-cp',os.pathsep.join([str(output),cp]),'VarianceContractsKt']); p.check_returncode(); kotlin = json.loads(p.stdout)
        assert kotlin['result'] == 'OK', kotlin
        for name, diagnostic in expected.items():
            p = run(tool+common+['-Xrender-internal-diagnostic-names',str(HERE/'variance-rejections'/name),'-d',str(folder/'rejected.jar')])
            assert p.returncode != 0, name
            assert '['+diagnostic+']' in p.stderr, (name,diagnostic,p.stderr)
            rejected.append({'source':name,'expected_diagnostic':diagnostic,'exit':p.returncode,'diagnostic':p.stderr})
    assert before == {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in jars}
    print(json.dumps({'compiler':info.stdout+info.stderr,'JVM_target':'17','build_diagnostics':compiled.stdout+compiled.stderr,
                      'Kotlin':kotlin,'Java':java_checks,'Java_refusals':java_rejected,'compiler_refusals':rejected,
                      'immutable_dependencies':[{'dependency_path':path,'sha256':digest}for path,digest in sorted(before.items())],
                      'scope':'Actual safe and explicit UnsafeVariance Kotlin contracts with eight specific diagnostic refusals; Java17 wildcard/copy/append checks and two compiler refusals. No behavioral-subtyping theorem engine, TypeScript/Native execution or performance proof.',
                      'cleanup':'Compiler/JVM children exited, temporary classes/jars removed, cached dependency hashes unchanged. No Gradle task, download, service/global setting or shared resource changed.'},indent=2))
if __name__ == '__main__':
    main()
