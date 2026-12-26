"""Called in a child process; exiting releases its owned dylib mapping."""
import ctypes as C
import json
import sys
class Quad(C.Structure):
    _fields_ = [(x, C.c_float) for x in ('a','b','c','d')]
class Pair(C.Structure):
    _fields_ = [('number',C.c_uint64), ('fraction',C.c_double)]
class Big(C.Structure):
    _fields_ = [(x,C.c_uint64) for x in ('a','b','c')]
lib=C.CDLL(sys.argv[1]); checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def bind(name,args,result):
    f=getattr(lib,name);f.argtypes=args;f.restype=result;return f
mix=bind('abi_mix',[C.c_uint64,C.c_double,C.c_uint64,C.c_double],C.c_double)
quad=bind('abi_quad',[C.c_float],Quad)
pair=bind('abi_pair',[C.c_uint64,C.c_double],Pair)
big=bind('abi_big',[C.c_uint64],Big)
read=bind('abi_read_v1',[C.c_uint32,C.c_size_t,C.POINTER(Pair)],C.c_int)
check('mixed scalar positions',mix(1,2,3,4)==49)
check('mixed scalar independent weights',mix(2,0.5,7,0.25)==33)
q=quad(0.5);check('four-float aggregate return',(q.a,q.b,q.c,q.d)==(0.5,1.5,2.5,3.5))
p=pair(2**63+17,0.25);check('mixed aggregate integer preserves precision',p.number==2**63+17)
check('mixed aggregate floating member',p.fraction==0.25)
b=big(2**64-1);check('indirect large aggregate and unsigned wrap',(b.a,b.b,b.c)==(2**64-1,0,1))
check('native long LP64',bind('abi_long_bytes',[],C.c_uint32)()==8)
check('pair native and ctypes size',bind('abi_pair_size',[],C.c_size_t)()==C.sizeof(Pair)==16)
check('pair native and ctypes offset',bind('abi_pair_fraction_offset',[],C.c_size_t)()==Pair.fraction.offset==8)
check('C wrapper of int overload',bind('abi_add_int',[C.c_int,C.c_int],C.c_int)(5,7)==12)
check('C wrapper of double overload',bind('abi_add_double',[C.c_double,C.c_double],C.c_double)(0.25,0.5)==0.75)
class Guarded(C.Structure):
    _fields_=[('before',C.c_uint64),('value',Pair),('after',C.c_uint64)]
g=Guarded(0x1234,Pair(7,0.25),0x5678)
ptr=C.cast(C.byref(g,Guarded.value.offset),C.POINTER(Pair))
snapshot=bytes(g)
check('version refused',read(2,C.sizeof(Pair),ptr)==1)
check('version failure writes nothing',bytes(g)==snapshot)
check('short buffer refused',read(1,C.sizeof(Pair)-1,ptr)==2)
check('short buffer writes nothing',bytes(g)==snapshot)
check('null pointer refused',read(1,C.sizeof(Pair),None)==3)
check('null failure changes no owned data',bytes(g)==snapshot)
check('accepted output status',read(1,C.sizeof(Pair),ptr)==0)
check('accepted fields',(g.value.number,g.value.fraction)==(42,0.5))
check('outside sentinels unchanged',(g.before,g.after)==(0x1234,0x5678))
print(json.dumps({'checks':len(checks),'conditions':checks,'library_scope':'host Darwin arm64 only; correct prototypes; no pointer is retained'}))
