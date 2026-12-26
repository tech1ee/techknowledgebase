"""macOS ARM64 + Xcode lab. Cross-target objects/IR are inspected, never run.
No downloads, global configuration changes, assembly injection or foreign VMs.
"""
from pathlib import Path
import hashlib,json,platform,re,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
INPUTS=['abi_contract.h','abi_contract.c','abi_overloads.cpp','AbiImports.swift','abi_ctypes.py','check_abi_contracts.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):
    p=subprocess.run([str(x)for x in args],text=True,capture_output=True,timeout=90)
    assert p.returncode==0,{'args':list(map(str,args)),'stdout':p.stdout,'stderr':p.stderr}
    return p.stdout
assert platform.system()=='Darwin'and platform.machine()=='arm64','lab requires macOS arm64'
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':sha(HERE/n)}for n in INPUTS]
clang=run(['xcrun','--find','clang']).strip();swift=run(['xcrun','--find','swiftc']).strip();nm=run(['xcrun','--find','nm']).strip();sdk=run(['xcrun','--show-sdk-path']).strip()
result={'versions':{'clang':run([clang,'--version']).splitlines()[0],'swift':run([swift,'--version']).splitlines()[0],'Python':platform.python_version()},'compile_inputs':inputs,'targets':{}}
with tempfile.TemporaryDirectory(prefix='tech-abi-') as td:
    d=Path(td)
    # Native files are separate objects with LTO disabled, so the boundary remains real.
    common=[clang,'-std=c17','-Wall','-Wextra','-Werror','-O2','-fno-lto','-isysroot',sdk]
    run([*common,'-c',HERE/'abi_contract.c','-o',d/'contract.o'])
    run([clang,'-x','c++','-std=c++20','-Wall','-Wextra','-Werror','-O2','-fno-lto','-isysroot',sdk,'-c',HERE/'abi_overloads.cpp','-o',d/'overloads.o'])
    run([clang,'-isysroot',sdk,'-dynamiclib',d/'contract.o',d/'overloads.o','-o',d/'libcontracts.dylib'])
    result['Python_native']=json.loads(run([sys.executable,HERE/'abi_ctypes.py',d/'libcontracts.dylib']))
    run([swift,'-sdk',sdk,'-swift-version','6','-warnings-as-errors','-O','-import-objc-header',HERE/'abi_contract.h',HERE/'AbiImports.swift',d/'contract.o',d/'overloads.o','-o',d/'swift-call'])
    result['Swift_native']=json.loads(run([d/'swift-call']))
    symbols=run([nm,'-g',d/'overloads.o'])
    assert '__Z3addii'in symbols and '__Z3adddd'in symbols and '_abi_add_int'in symbols and '_abi_add_double'in symbols
    result['native_symbols']=symbols.strip().splitlines()
    profiles=[('Darwin-arm64','arm64-apple-macos14.0',b'\xcf\xfa\xed\xfe'),('Linux-AArch64','aarch64-unknown-linux-gnu',b'\x7fELF'),('Linux-AMD64','x86_64-unknown-linux-gnu',b'\x7fELF'),('Windows-x64','x86_64-pc-windows-msvc',b'\x64\x86')]
    for name,triple,magic in profiles:
        base=[clang,'-target',triple,'-ffreestanding','-std=c17','-O2','-fno-lto','-Wall','-Wextra','-Werror']
        obj=d/(name+'.o');ir=d/(name+'.ll');asm=d/(name+'.s')
        run([*base,'-c',HERE/'abi_contract.c','-o',obj]);run([*base,'-S','-emit-llvm',HERE/'abi_contract.c','-o',ir]);run([*base,'-S',HERE/'abi_contract.c','-o',asm])
        assert obj.read_bytes().startswith(magic),name
        text=ir.read_text();defs=[x for x in text.splitlines()if x.startswith('define ')]
        long_body=re.search(r'define[^\n]*@abi_long_bytes\([^)]*\)[^{]*\{(.*?)\n}',text,re.S).group(1)
        width=int(re.search(r'ret i32 (\d+)',long_body).group(1));assert width==(4 if name=='Windows-x64'else 8)
        pair_def=next(x for x in defs if '@abi_pair('in x);quad_def=next(x for x in defs if '@abi_quad('in x);big_def=next(x for x in defs if '@abi_big('in x)
        assert 'sret(%struct.AbiBig)'in big_def
        if name=='Windows-x64':assert 'sret(%struct.AbiPair)'in pair_def and 'sret(%struct.AbiQuad)'in quad_def
        elif name=='Linux-AMD64':assert 'define' in pair_def and '{ i64, double }'in pair_def and '{ <2 x float>, <2 x float> }'in quad_def
        else:assert '[2 x i64]'in pair_def and '%struct.AbiQuad @abi_quad'in quad_def
        # Retain exact assembly for the four discussed calls, not merely LLVM prototypes.
        assembly=asm.read_text();blocks={}
        for f in ['abi_mix','abi_quad','abi_pair','abi_big']:
            start=re.search(r'^_?'+f+r':[^\n]*\n',assembly,re.M);assert start
            tail=assembly[start.end():];end=re.search(r'^\s*(?:\.cfi_endproc|\.seh_endproc|\.Lfunc_end\d+:|[#;]\s*-- End function)',tail,re.M)
            if end:tail=tail[:end.start()]
            else:tail=tail[:tail.find('\n\n')]
            blocks[f]=tail.strip()
        if name in ['Darwin-arm64','Linux-AArch64']:
            assert 'x0' in blocks['abi_mix'] and 'x1' in blocks['abi_mix'] and 'd1' in blocks['abi_mix']
            assert 's3' in blocks['abi_quad'] and 'x1, d0' in blocks['abi_pair']
            assert '[x8]' in blocks['abi_big']
        elif name=='Linux-AMD64':
            assert '%rdi' in blocks['abi_mix'] and '%rsi' in blocks['abi_mix'] and '%xmm1' in blocks['abi_mix']
            assert '%rax' in blocks['abi_pair'] and '%xmm1' in blocks['abi_quad']
            assert '%rsi, (%rdi)' in blocks['abi_big']
        else:
            assert '%rcx' in blocks['abi_mix'] and '%r8' in blocks['abi_mix'] and '%xmm3' in blocks['abi_mix']
            assert '%xmm2, 8(%rcx)' in blocks['abi_pair']
            assert '%rdx, (%rcx)' in blocks['abi_big']
        result['targets'][name]={'triple':triple,'executed':name=='Darwin-arm64','object_magic':magic.hex(),'object_sha256':sha(obj),'LLVM_definitions':defs,'long_bytes':width,'assembly':blocks,'data_layout':next(x for x in text.splitlines()if x.startswith('target datalayout'))}
    result['cleanup']='All owned native child processes completed. Temporary objects, IR, assembly, dylib mapping and Swift executable removed; no cross-target execution.'
assert all(sha(HERE/n)==x['sha256']for n,x in zip(INPUTS,inputs))
print(json.dumps(result,indent=2))
