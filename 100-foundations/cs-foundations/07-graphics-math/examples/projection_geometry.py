"""RH, negative-Z-forward, column-vector projection teaching constructors.
Depth endpoints are explicit; far=None selects a derived infinite limit.
"""
import math,struct
from matrix_geometry import matrix,apply
from homogeneous_geometry import cartesian

def finite(*values):
    if not all(math.isfinite(v)for v in values):raise ValueError('finite parameters required')

def depth_endpoints(depth='zero_to_one',reverse=False):
    if depth=='zero_to_one':a,b=0.,1.
    elif depth=='negative_one_to_one':a,b=-1.,1.
    else:raise ValueError('unknown clip-depth convention')
    return (b,a)if reverse else(a,b)

def depth_coefficients(near,far,depth='zero_to_one',reverse=False):
    finite(near)
    if near<=0:raise ValueError('positive perspective near distance required')
    zn,zf=depth_endpoints(depth,reverse)
    if far is None:return -zf,(zn-zf)*near
    finite(far)
    if far<=near:raise ValueError('perspective far must exceed near')
    ratio=near/far;den=1-ratio
    if den==0:raise ValueError('unresolvable near/far separation')
    a=(zn*ratio-zf)/den;b=(zn-zf)*near/den
    finite(a,b);return a,b

def frustum(left,right,bottom,top,near,far,depth='zero_to_one',reverse=False):
    finite(left,right,bottom,top)
    if not left<right or not bottom<top:raise ValueError('ordered frustum extents required')
    a,b=depth_coefficients(near,far,depth,reverse)
    return matrix(((2*near/(right-left),0,(right+left)/(right-left),0),
                   (0,2*near/(top-bottom),(top+bottom)/(top-bottom),0),
                   (0,0,a,b),(0,0,-1,0)))

def perspective(fov_y,aspect,near,far,depth='zero_to_one',reverse=False):
    finite(fov_y,aspect)
    if not 0<fov_y<math.pi or aspect<=0:raise ValueError('FOV in (0,pi), positive aspect required')
    a,b=depth_coefficients(near,far,depth,reverse);s=1/math.tan(fov_y/2)
    return matrix(((s/aspect,0,0,0),(0,s,0,0),(0,0,a,b),(0,0,-1,0)))

def orthographic(left,right,bottom,top,near,far,depth='zero_to_one',reverse=False):
    finite(left,right,bottom,top,near,far)
    if not left<right or not bottom<top or not near<far:raise ValueError('ordered orthographic volume required')
    zn,zf=depth_endpoints(depth,reverse);a=(zn-zf)/(far-near);b=zn+a*near
    return matrix(((2/(right-left),0,0,-(right+left)/(right-left)),
                   (0,2/(top-bottom),0,-(top+bottom)/(top-bottom)),(0,0,a,b),(0,0,0,1)))

def ndc(projection,point):return cartesian(apply(projection,(*point,1)))

def distance_from_ndc(z,a,b):
    finite(z,a,b);den=z+a
    if den==0:return math.inf
    value=b/den
    if not math.isfinite(value):raise ValueError('unrepresentable reconstructed distance')
    return value

def binary32(value):
    finite(value)
    return struct.unpack('>f',struct.pack('>f',value))[0]

def storage_error(distance,near=.1,reverse=False):
    """Infinite far, ideal Python64 depth map -> binary32 storage -> Python64 inverse.
    Isolates scalar depth quantization, not full float32 matrix/GPU arithmetic.
    """
    finite(distance,near)
    if near<=0 or distance<near:raise ValueError('distance must be at least positive near')
    exact=near/distance if reverse else 1-near/distance
    quantized=binary32(exact)
    if reverse:
        reconstructed = near / quantized if quantized != 0 else math.inf
    else:
        reconstructed = near / (1 - quantized) if quantized != 1 else math.inf
    return {'depth':exact,'stored':quantized,'reconstructed':reconstructed,'absolute_error':abs(reconstructed-distance),'relative_error':abs(reconstructed-distance)/distance}
