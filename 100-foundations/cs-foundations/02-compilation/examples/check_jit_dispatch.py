"""Observe one actual owned HotSpot17 specialization/refusal schedule, not speed."""
from pathlib import Path
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent

def run(args):return subprocess.run(args,capture_output=True,text=True,timeout=45)


def main():
    java,javac=shutil.which('java'),shutil.which('javac');assert java and javac
    version=run([java,'-version']);version.check_returncode()
    with tempfile.TemporaryDirectory(prefix='tech-jit-') as folder:
        temp=Path(folder);log=temp/'compilation.xml'
        p=run([javac,'--release','17','-Xlint:all','-Werror','-d',str(temp),str(HERE/'JitDispatchLab.java')]);p.check_returncode()
        modes={}
        for name,flags in [('interpreter',['-Xint']),('controlled_C2',['-Xbatch','-XX:-TieredCompilation','-XX:CompileThreshold=500','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(log),'-XX:CompileCommand=compileonly,JitDispatchLab::dispatch'])]:
            p=run([java,*flags,'-cp',str(temp),'JitDispatchLab']);p.check_returncode()
            result=json.loads(next(line[len('RESULT '):]for line in p.stdout.splitlines()if line.startswith('RESULT ')))
            assert result['checks']==6
            modes[name]={'flags':flags,'result':result,'stderr':p.stderr}
        assert modes['interpreter']['result']==modes['controlled_C2']['result']
        root=ET.parse(log).getroot()
        events=root.find('tty')
        assert events is not None,[e.tag for e in root]
        compiled=[dict(e.attrib)for e in events.findall('nmethod')if 'JitDispatchLab dispatch 'in e.attrib.get('method','')]
        assert any(e.get('compiler')=='c2'for e in compiled),compiled
        # Runtime traps are direct children of tty, unlike sites inside compiler tasks.
        traps=[]
        for event in events.findall('uncommon_trap'):
            frames=[dict(e.attrib)for e in event.findall('jvms')]
            if any('JitDispatchLab dispatch 'in e.get('method','')for e in frames):
                traps.append({'event':dict(event.attrib),'frames':frames})
        assert any(t['event'].get('reason')=='class_check'for t in traps),traps
        invalidations=[dict(e.attrib)for e in events.findall('make_not_entrant')]
        jit=getattr(sys,'_jit',None)
        python_jit={'version':sys.version,'api_present':jit is not None,'available':jit.is_available() if jit else None,'enabled':jit.is_enabled() if jit else None}
        report={'platform':platform.platform(),'java_version':version.stdout+version.stderr,'modes':modes,'C2_nmethods':compiled,'runtime_dispatch_traps':traps,'make_not_entrant_events':invalidations,'CPython_build_observation':python_jit,'scope':'Six Java semantic assertions repeated in interpreted and controlled C2 modes; identical structured results. Actual top-level runtime class_check trap and C2 dispatch nmethod observed. compileonly/Xbatch/no-tiered/threshold500 are owned diagnostic schedule, not production defaults or threshold guarantees. No timing, code-size, benchmark, all-JIT, JDK27, V8/PyPy/Graal execution proof. make_not_entrant alone is not evidence of active-frame deoptimization.'}
    report['cleanup']='Both owned JVM children exited; temporary classes and compilation XML removed. Flags apply only to own child commands; no shared JVM/service, global VM flags, package or JIT setting changed.'
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
