"""Owned native layout/vectorization evidence and read-only OS hardware metadata."""
from pathlib import Path
import json
import platform
import re
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent

def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=30)


def main():
    compiler=run(['xcrun','--find','clang']);compiler.check_returncode()
    sdk=run(['xcrun','--sdk','macosx','--show-sdk-path']);sdk.check_returncode()
    version=run([compiler.stdout.strip(),'--version']);version.check_returncode()
    args=[compiler.stdout.strip(),'-isysroot',sdk.stdout.strip(),'-std=c11','-O3','-ffp-contract=off','-Wall','-Wextra','-Werror']
    metadata={}
    for key in ['hw.cachelinesize','hw.pagesize','hw.physicalcpu','hw.logicalcpu','machdep.cpu.brand_string']:
        p=run(['sysctl','-n',key]);metadata[key]={'exit_code':p.returncode,'value':p.stdout.strip() if p.returncode==0 else None}
    with tempfile.TemporaryDirectory(prefix='tech-cpu-') as folder:
        temp=Path(folder);binary=temp/'layout';ir=temp/'layout.ll'
        build=run(args+['-Rpass=loop-vectorize',str(HERE/'cpu_layout_lab.c'),'-o',str(binary)]);build.check_returncode()
        p=run([str(binary)]);p.check_returncode();native=json.loads(p.stdout);assert native['checks']==5
        p=run(args+['-S','-emit-llvm',str(HERE/'cpu_layout_lab.c'),'-o',str(ir)]);p.check_returncode()
        text=ir.read_text();body=re.search(r'^define[^\n]*@scale_nonoverlap\([^\n]*\).*?\{(.*?)^\}',text,re.M|re.S)
        assert body is not None
        vector_types=sorted(set(re.findall(r'<\d+ x float>',body.group(1))))
        assert vector_types and 'vectorized loop' in build.stderr
        report={'platform':platform.platform(),'compiler':version.stdout,'native':native,'vector_float_types_in_scale_IR':vector_types,'vectorization_remarks':build.stderr,'OS_read_only_metadata':metadata,'scope':'Five aggregate native result/bounds conditions;128 element comparisons count as one declared output-array condition. Actual installed compiler emits vector float IR inside scale_nonoverlap. restrict promise honored with separate input/output arrays, exact small values and FP contraction disabled. No timings, PMU/cache-hit/branch-prediction observation, all-CPU register/cache/ISA mapping or physical layout guarantee. sysctl values are OS-reported metadata, not a complete heterogeneous-core cache topology.'}
    report['cleanup']='Owned compiler/program children exited; temporary executable and IR removed. Read-only sysctl queries only; no affinity, cache flush, frequency, power, kernel parameter or shared VM/service changes.'
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
