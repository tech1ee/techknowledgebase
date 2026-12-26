"""Owned buffers, borrowed views and synchronous callback exception barrier."""
import ctypes as C
import json,sys
lib=C.CDLL(sys.argv[1]);checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def bind(name,args,result):
    f=getattr(lib,name);f.argtypes=args;f.restype=result;return f
U8=C.c_uint8;P8=C.POINTER(U8)
create=bind('ffi_bytes_create',[P8,C.c_size_t],C.c_void_p)
data=bind('ffi_bytes_data',[C.c_void_p],P8)
size=bind('ffi_bytes_size',[C.c_void_p],C.c_size_t)
destroy=bind('ffi_bytes_destroy',[C.c_void_p],None)
live=bind('ffi_live_owners',[],C.c_size_t)
check('initial owners',live()==0)
raw='A\x00😀'.encode('utf-8');source=(U8*len(raw)).from_buffer_copy(raw)
owner=create(source,len(raw));check('allocated owner',bool(owner))
try:
    check('one live owner',live()==1)
    check('explicit byte length',size(owner)==6)
    check('embedded zero and full UTF8 bytes',C.string_at(data(owner),size(owner))==raw)
    source[0]=ord('Z')
    check('native storage copied source',C.string_at(data(owner),size(owner))==raw)
    snapshot=C.string_at(data(owner),size(owner))
finally:destroy(owner)
check('paired release',live()==0)
check('managed snapshot outlives owner',snapshot.decode('utf-8')=='A\x00😀')
empty=create(None,0);check('empty owner exists',bool(empty))
try:
    check('empty has zero length',size(empty)==0)
    check('empty borrow is null',not data(empty))
finally:destroy(empty)
check('empty release',live()==0)
check('null nonempty input refused',not create(None,1))
check('rejection has no allocation',live()==0)
destroy(None);check('null destroy is specified no-op',live()==0)
Visit=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32)
visit=bind('ffi_visit',[C.c_uint32,Visit,C.c_void_p],C.c_int)
values=[];total=C.c_uint64(0)
@Visit
def collect(context,value):
    values.append(value)
    C.cast(context,C.POINTER(C.c_uint64))[0]+=value
    return 0
check('callback success',visit(4,collect,C.byref(total))==0)
check('ordered callback values',values==[0,1,2,3])
check('opaque context roundtrip',total.value==6)
check('empty visits call nobody',visit(0,collect,None)==0 and values==[0,1,2,3])
errors=[];attempts=[]
@Visit
def guarded(_context,value):
    try:
        attempts.append(value)
        if value==2:raise ValueError('application refused value 2')
        return 0
    except Exception as error:
        errors.append(error)
        return 17
check('callback status stops native loop',visit(5,guarded,None)==17)
check('no callback after failure',attempts==[0,1,2])
check('exception retained outside C',len(errors)==1 and isinstance(errors[0],ValueError))
try:raise errors[0]
except ValueError as e:check('exception reraised after native return',str(e)=='application refused value 2')
check('null callback refused',visit(1,Visit(),None)==-1)
check('final owners zero',live()==0)
print(json.dumps({'checks':len(checks),'conditions':checks,'scope':'Synchronous callbacks strongly referenced until return. No borrowed pointer is dereferenced after destroy; copied Python bytes survive.'}))
