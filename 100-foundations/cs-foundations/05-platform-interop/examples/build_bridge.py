"""Generate an out-of-line CFFI API module using existing local dependencies.
Usage: python3 build_bridge.py OUTPUT_DIRECTORY [--bad-declaration]
The output directory must be task-owned. No package installation is performed.
"""
from pathlib import Path
import cffi,hashlib,json,subprocess,sys,sysconfig
HERE=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
bad='--bad-declaration'in sys.argv[2:]
name='_tech_scale_bad'if bad else'_tech_scale'
builder=cffi.FFI()
builder.cdef('int bridge_api_version(void);\n'+('int bridge_scale(int value,int factor,int extra,int *output);'if bad else'int bridge_scale(int value,int factor,int *output);'))
sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
builder.set_source(name,'#include "bridge_api.h"',include_dirs=[str(HERE)],sources=[str(HERE/'bridge_api.c')],extra_compile_args=['-isysroot',sdk,'-O2','-fno-lto','-Werror'],extra_link_args=['-isysroot',sdk])
# The public C emitter can integrate with an existing native build system.
source=out/(name+'.c')
builder.emit_c_code(str(source))
compiled=out/(name+sysconfig.get_config_var('EXT_SUFFIX'))
clang=subprocess.check_output(['xcrun','--find','clang'],text=True).strip()
subprocess.run([clang,'-isysroot',sdk,'-std=c17','-O2','-fno-lto','-Werror','-bundle','-undefined','dynamic_lookup','-I',sysconfig.get_paths()['include'],'-I',str(HERE),str(source),str(HERE/'bridge_api.c'),'-o',str(compiled)],check=True)
(out/'build-evidence.json').write_text(json.dumps({'cffi':cffi.__version__,'module':name,'extension_path':str(compiled),'generated_C_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'extension_sha256':hashlib.sha256(compiled.read_bytes()).hexdigest(),'generated_C_bytes':source.stat().st_size},indent=2)+'\n')
