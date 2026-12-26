"""JVM metadata, Kotlin descriptions, constructive validation and Java-facing APIs."""
from pathlib import Path
import hashlib
import json
import os
import re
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
    input_paths = [Path(__file__).resolve(), HERE/'ErasureJava.java', HERE/'ErasureContracts.kt', HERE/'ErasureJavaClient.java',
                   *sorted((HERE/'erasure-rejections').glob('*.kt')), *sorted((HERE/'erasure-rejections').glob('*.java'))]
    input_hashes = {str(p.relative_to(HERE.parents[3])):hashlib.sha256(p.read_bytes()).hexdigest() for p in input_paths}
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
    expected = {'erased_check.kt':'CANNOT_CHECK_FOR_ERASED','erased_class.kt':'TYPE_PARAMETER_AS_REIFIED',
                'reified_noninline.kt':'REIFIED_TYPE_PARAMETER_NO_INLINE','reified_forward.kt':'TYPE_PARAMETER_AS_REIFIED',
                'clashing.kt':'CONFLICTING_JVM_DECLARATIONS'}
    refusals = []
    with tempfile.TemporaryDirectory(prefix='tech-erasure-') as folder:
        folder = Path(folder)
        p = run(['javac','--release','17','-Xlint:all','-Werror','-d',str(folder),str(HERE/'ErasureJava.java')]); p.check_returncode()
        p = run(['java','-cp',str(folder),'ErasureJava']); p.check_returncode(); java = json.loads(p.stdout)
        cp = os.pathsep.join(map(str,[stdlib,annotations,folder]))
        common = ['-no-stdlib','-no-reflect','-jvm-target','17','-classpath',cp]
        output = folder/'contracts.jar'
        compiled = run(tool+common+['-Werror',str(HERE/'ErasureContracts.kt'),'-d',str(output)]); compiled.check_returncode()
        p = run(['java','-cp',os.pathsep.join([str(output),cp]),'ErasureApi']); p.check_returncode(); kotlin = json.loads(p.stdout)
        full = os.pathsep.join([str(output),cp])
        p = run(['javac','--release','17','-Xlint:all','-Werror','-classpath',full,'-d',str(folder),str(HERE/'ErasureJavaClient.java')]); p.check_returncode()
        p = run(['java','-cp',full,'ErasureJavaClient']); p.check_returncode(); client = json.loads(p.stdout)
        bounded = run(['javap','-classpath',str(folder),'-p','-s','ErasureJava$Bounded']); bounded.check_returncode()
        bridge = run(['javap','-classpath',str(folder),'-p','-c','-v','ErasureJava$StringReceiver']); bridge.check_returncode()
        api = run(['javap','-classpath',str(output),'-p','-c','-v','ErasureApi']); api.check_returncode()
        assert int.from_bytes((folder/'ErasureJava.class').read_bytes()[6:8], 'big') == 61
        assert 'major version: 61' in api.stdout
        assert 'descriptor: ()Ljava/lang/CharSequence;' in bounded.stdout
        assert 'ACC_BRIDGE, ACC_SYNTHETIC' in bridge.stdout and 'checkcast' in bridge.stdout and 'java/lang/String' in bridge.stdout
        match = re.search(r'public static final <T extends java.lang.Object> boolean matches\(java.lang.Object\);(.*?)(?=\n  public)',api.stdout,re.S)
        assert match and 'ACC_SYNTHETIC' in match[1], 'reified method flags'
        concrete = re.search(r'public static final boolean matchesText\(java.lang.Object\);(.*?)(?=\n  public)', api.stdout, re.S)
        assert concrete and 'instanceof' in concrete[1] and 'java/lang/String' in concrete[1]
        for name, diagnostic in expected.items():
            p = run(tool+common+['-Xrender-internal-diagnostic-names',str(HERE/'erasure-rejections'/name),'-d',str(folder/'rejected.jar')])
            assert p.returncode != 0 and '['+diagnostic+']' in p.stderr, (name,diagnostic,p.stderr)
            refusals.append({'source':name,'expected_diagnostic':diagnostic,'exit':p.returncode,'diagnostic':p.stderr})
        p = run(['javac','--release','17','-XDrawDiagnostics','-classpath',full,'-d',str(folder),str(HERE/'erasure-rejections/ReifiedJava.java')])
        assert p.returncode != 0 and 'compiler.err.cant.resolve.location.args' in p.stderr, p.stderr
        java_refusal = {'source':'ReifiedJava.java','exit':p.returncode,'diagnostic':p.stderr,'scope':'Same classpath successfully compiles concrete wrappers, explicit Class token, renamed overloads and ordinary inline call; only synthetic reified call rejected.'}
        inspection = {'classfile_major_versions':{'Java':61,'Kotlin':61},'bounded_descriptor':'get()Ljava/lang/CharSequence;',
                      'bridge':'ACC_BRIDGE,ACC_SYNTHETIC and String checkcast observed',
                      'reified_method':'matches(Object) marked ACC_SYNTHETIC; ordinary Java compiler does not resolve it',
                      'concrete_wrapper':'matchesText body has instanceof java/lang/String',
                      'javap_output_sha256':{'bounded':hashlib.sha256(bounded.stdout.encode()).hexdigest(),
                                             'bridge':hashlib.sha256(bridge.stdout.encode()).hexdigest(),
                                             'Kotlin_API':hashlib.sha256(api.stdout.encode()).hexdigest()}}
    assert before == {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in jars}
    assert input_hashes == {str(p.relative_to(HERE.parents[3])):hashlib.sha256(p.read_bytes()).hexdigest() for p in input_paths}
    print(json.dumps({'compiler':info.stdout+info.stderr,'JVM_target':'17','build_diagnostics':compiled.stdout+compiled.stderr,
                      'Kotlin':kotlin,'Java':java,'Java_API_client':client,'Kotlin_refusals':refusals,'Java_refusal':java_refusal,
                      'artifact_inspection':inspection,'compile_inputs':[{'input_path':path,'sha256':digest}for path,digest in sorted(input_hashes.items())],
                      'immutable_dependencies':[{'dependency_path':path,'sha256':digest}for path,digest in sorted(before.items())],
                      'scope':'Actual JVM metadata/bridge/array/token, Kotlin KType/primitive token/constructive validator, JvmName and Java API contracts. Immediate-subclass TypeRef is a deliberately narrow reflection exercise, not a production generic resolver. Validator receives an already materialized single-thread collection, bounds declared element/code-unit rules and copies element slots; no JSON parser memory/concurrent mutation/authorization proof. No Gson/serialization/Android/CLR engine or performance execution.',
                      'cleanup':'Compiler/JVM children exit, temporary classes/jars removed, eight existing compiler dependency hashes unchanged; no Gradle task, download, shared service or global setting.'},indent=2))
if __name__ == '__main__':
    main()
