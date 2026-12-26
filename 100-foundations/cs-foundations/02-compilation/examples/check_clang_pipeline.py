"""Owned macOS/Xcode compile/link experiment; no package or global build changes."""
from pathlib import Path
import json
import platform
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

def run(arguments, **kwargs):
    return subprocess.run(arguments, capture_output=True, text=True, timeout=30, **kwargs)


def main():
    clang = run(['xcrun','--find','clang']); clang.check_returncode()
    compiler = clang.stdout.strip()
    version = run([compiler,'--version']); version.check_returncode()
    conditions = []
    def verify(condition, label):
        assert condition, label
        conditions.append(label)
    sdk = run(['xcrun','--sdk','macosx','--show-sdk-path']); sdk.check_returncode()
    base = [compiler,'-isysroot',sdk.stdout.strip(),'-std=c11','-Wall','-Wextra','-Werror']
    with tempfile.TemporaryDirectory(prefix='tech-compilation-') as folder:
        temp = Path(folder)
        source = HERE/'score.c'
        pre = run(base+['-E','-P',str(source)]); pre.check_returncode()
        verify('input * 3 + 7' in pre.stdout and '#define MULTIPLIER' not in pre.stdout,
               'preprocessing expands macro and included function declarations')
        ast = run(base+['-Xclang','-ast-dump','-fsyntax-only',str(source)]); ast.check_returncode()
        verify('FunctionDecl' in ast.stdout and 'BinaryOperator' in ast.stdout,
               'Clang AST dump contains function and binary expression nodes')
        ir = {}
        for level in ('0','2'):
            output = temp/f'score-O{level}.ll'
            result = run(base+[f'-O{level}','-S','-emit-llvm',str(source),'-o',str(output)]); result.check_returncode()
            ir[level] = output.read_text()
            verify('target triple' in ir[level] and '@score(' in ir[level], f'O{level} LLVM module has target and score definition')
            verify(bool(re.search(r'define[^\n]*@constant_score\([^)]*\).*?ret i32 14', ir[level], re.S)),
                   f'O{level} constant expression is already represented as return 14')
        assembly = temp/'score.s'
        result = run(base+['-O2','-S',str(source),'-o',str(assembly)]); result.check_returncode()
        verify('_score:' in assembly.read_text(), 'native target assembly exports score label')
        score_object, main_object = temp/'score.o', temp/'main.o'
        for src, obj in [(source,score_object),(HERE/'score_main.c',main_object)]:
            result = run(base+['-O2','-c',str(src),'-o',str(obj)]); result.check_returncode()
            verify(obj.stat().st_size > 0, f'{src.name} creates separate nonempty object')
        symbols = run(['xcrun','nm','-g',str(main_object)]); symbols.check_returncode()
        verify(bool(re.search(r'\bU _score\b',symbols.stdout)), 'main object retains undefined score reference before linking')
        executable = temp/'scores'
        missing = run(base+[str(main_object),'-o',str(executable)])
        verify(missing.returncode != 0 and '_score' in missing.stderr and 'Undefined symbols' in missing.stderr,
               'linking main alone refuses unresolved score symbol')
        linked = run(base+[str(main_object),str(score_object),'-o',str(executable)]); linked.check_returncode()
        verify(executable.exists(), 'linking both objects produces executable')
        result = run([str(executable)]); result.check_returncode()
        expected = '-3:-2\n0:7\n5:22\nconstant:14\n'
        verify(result.stdout == expected, 'linked native program matches bounded expected outputs')
        invalid = {}
        for name, text, diagnostic in [
            ('syntax','int broken(void) { return 2 + ; }','expected expression'),
            ('semantic','int broken(void) { return absent; }',"undeclared identifier 'absent'")]:
            path = temp/f'{name}.c';path.write_text(text)
            result = run(base+['-fsyntax-only',str(path)])
            verify(result.returncode != 0 and diagnostic in result.stderr, f'{name} failure has specific expected diagnostic')
            invalid[name] = {'exit_code':result.returncode,'stderr':result.stderr}
        phi_binary = temp/'phi-bonus'
        phi_build = run(base+['-Wno-override-module',str(HERE/'phi_bonus.ll'),'-o',str(phi_binary)])
        phi_build.check_returncode()
        phi_run = run([str(phi_binary)])
        verify(phi_run.returncode == 0, 'LLVM phi fixture selects both incoming predecessor values correctly')
        report = {'platform':platform.platform(),'compiler':version.stdout,'checks':len(conditions),'assertions':conditions,
                  'native_output':expected,'expected_link_refusal':{'exit_code':missing.returncode,'stderr':missing.stderr},
                  'expected_frontend_refusals':invalid,'IR_versions':{k:re.search(r'!\"Apple clang version[^\n]*',v).group(0) if re.search(r'!\"Apple clang version[^\n]*',v) else 'see compiler version' for k,v in ir.items()},
                  'scope':'Actual preprocessing, AST, LLVM emission, target assembly, separate objects, undefined symbols, linking and bounded execution. Constant folding already occurs at O0; no instruction count, latency, portability or all-input C overflow proof.'}
    report['cleanup'] = 'All compiler/program children exited; owned temporary IR, assembly, objects, invalid sources and executable removed. No package install, shared build/cache/VM or global compiler settings changed.'
    print(json.dumps(report,indent=2))

if __name__ == '__main__': main()
