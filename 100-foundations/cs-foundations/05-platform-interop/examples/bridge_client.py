"""Run with generated-extension directory as argv[1]."""
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import _tech_scale as generated
from bridge_adapter import ScaleBridge,MIN_INT,MAX_INT
ffi,lib=generated.ffi,generated.lib
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
check('compiled int width',ffi.sizeof('int')==4)
check('supported native version',lib.bridge_api_version()==1)
out=ffi.new('int *',99)
check('raw success status',lib.bridge_scale(6,7,out)==0)
check('raw success value',out[0]==42)
out[0]=99
check('raw overflow status',lib.bridge_scale(MAX_INT,2,out)==1)
check('raw failure unchanged',out[0]==99)
check('raw null output status',lib.bridge_scale(1,2,ffi.NULL)==2)
check('raw negative operation',lib.bridge_scale(-6,7,out)==0 and out[0]==-42)
bridge=ScaleBridge(generated)
check('adapter ordinary success',bridge.scale(6,7)==42)
check('adapter zero',bridge.scale(0,MAX_INT)==0)
check('adapter minimum boundary',bridge.scale(MIN_INT,1)==MIN_INT)
check('adapter maximum boundary',bridge.scale(MAX_INT,1)==MAX_INT)
for name,args,kind in [
 ('native positive overflow',(MAX_INT,2),OverflowError),
 ('native negative overflow',(MIN_INT,-1),OverflowError),
 ('value input range',(MAX_INT+1,1),OverflowError),
 ('factor input range',(1,MIN_INT-1),OverflowError),
 ('boolean value',(True,1),TypeError),
 ('boolean factor',(1,False),TypeError),
 ('float coercion',(1.0,2),TypeError),
 ('text coercion',('1',2),TypeError),
 ('null coercion',(1,None),TypeError)]:
 caught=False
 try:bridge.scale(*args)
 except kind:caught=True
 check(name,caught)
check('adapter works after refusals',bridge.scale(7,-6)==-42)
missing=False
try:lib.bridge_unknown
except AttributeError:missing=True
check('generated namespace exposes declared API only',missing)
print(json.dumps({'checks':len(checks),'conditions':checks,'scope':'Actual generated CFFI API module; semantic adapter is handwritten. Synchronous output borrow only, no native allocation or callback retention.'}))
