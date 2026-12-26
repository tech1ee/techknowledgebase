"""Compile two shaders offline and inspect SPIR-V semantic instructions.
Usage: python3 check_vector_shaders.py /path/to/glslc /path/to/core.grammar.json /path/to/extinst.glsl.std.450.grammar.json
No device, pipeline creation, dispatch, drawing or timing is performed.
"""
from pathlib import Path
import hashlib,json,struct,subprocess,sys,tempfile
HERE=Path(__file__).resolve().parent
compiler=Path(sys.argv[1]);core=json.loads(Path(sys.argv[2]).read_text());ext=json.loads(Path(sys.argv[3]).read_text())
op={x['opname']:x['opcode']for x in core['instructions']};extended={x['opcode']:x['opname']for x in ext['instructions']}
inputs=[{'input_path':str((HERE/n).relative_to(HERE.parents[3])),'sha256':hashlib.sha256((HERE/n).read_bytes()).hexdigest()}for n in ['vector_helpers.glsl','vector_lighting.frag','vector_normal.comp','check_vector_shaders.py']]
version=subprocess.run([str(compiler),'--version'],capture_output=True,text=True,check=True)
records=[]
with tempfile.TemporaryDirectory(prefix='tech-vector-shaders-')as td:
 for name,stage,model,required in [('vector_lighting.frag','frag',4,'Reflect'),('vector_normal.comp','comp',5,'Cross')]:
    target=Path(td)/(name+'.spv');p=subprocess.run([str(compiler),'--target-env=vulkan1.1','-fshader-stage='+stage,'-I',str(HERE),str(HERE/name),'-o',str(target)],capture_output=True,text=True);p.check_returncode();assert not p.stderr and not p.stdout
    raw=target.read_bytes();assert len(raw)%4==0;words=struct.unpack('<'+'I'*(len(raw)//4),raw);assert words[0]==0x07230203
    parsed=[];cursor=5
    while cursor<len(words):
        size=words[cursor]>>16;code=words[cursor]&0xffff;assert size>0 and cursor+size<=len(words)
        parsed.append((code,words[cursor+1:cursor+size]));cursor+=size
    assert cursor==len(words)
    imports={args[0]:struct.pack('<'+'I'*(len(args)-1),*args[1:]).split(b'\0')[0].decode()for code,args in parsed if code==op['OpExtInstImport']}
    used=[extended[args[3]]for code,args in parsed if code==op['OpExtInst']and imports.get(args[2])=='GLSL.std.450']
    assert required in used and any(code==op['OpDot']for code,args in parsed)
    assert any(code==op['OpEntryPoint']and args[0]==model for code,args in parsed)
    records.append({'source':name,'stage':stage,'SPIRV_version_word':hex(words[1]),'SPIRV_sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'entrypoint_model':model,'core_dot_instructions':sum(code==op['OpDot']for code,args in parsed),'GLSL_std450_instructions':sorted(set(used))})
assert all(hashlib.sha256((HERE.parents[3]/x['input_path']).read_bytes()).hexdigest()==x['sha256']for x in inputs)
print(json.dumps({'compiler':version.stdout+version.stderr,'target':'Vulkan1.1','compile_inputs':inputs,'grammar_inputs':[{'dependency_path':str(Path(p)),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()}for p in sys.argv[2:4]],'shaders':records,'scope':'Offline compilation plus bounded binary structure/entrypoint/semantic-instruction inspection. Not an independent full SPIRV validator, successful driver pipeline, actual GPU result or hardware instruction/throughput measurement. Cross/Reflect are GLSL.std450 extended instructions, not proof of special silicon operations.','cleanup':'Owned compiler children completed and temporary SPIRV files removed. Existing NDK toolchain read only.'},indent=2))
