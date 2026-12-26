"""Finite Python 3D teaching operations, not a SIMD/GPU or exact arithmetic library.
Normalization is scaled to avoid squaring huge/tiny raw components. Other
operations reject nonrepresentable intermediate/results; they are not a fully
scaled arbitrary-range dot/cross solver. Every operand must share a frame/unit.
"""
from dataclasses import dataclass
import math
Vec3=tuple[float,float,float]

def vec(value)->Vec3:
    if len(value)!=3:raise ValueError('three components required')
    result=tuple(float(x)for x in value)
    if not all(math.isfinite(x)for x in result):raise ValueError('finite components required')
    return result

def finite(value):
    if not math.isfinite(value):raise OverflowError('result outside finite float range')
    return value

def add(a,b):return tuple(finite(x+y)for x,y in zip(vec(a),vec(b)))
def sub(a,b):return tuple(finite(x-y)for x,y in zip(vec(a),vec(b)))
def scale(a,k):
    k=float(k)
    if not math.isfinite(k):raise ValueError('finite scale required')
    return tuple(finite(x*k)for x in vec(a))
def dot(a,b):return finite(math.fsum(finite(x*y)for x,y in zip(vec(a),vec(b))))
def cross(a,b):
    x,y,z=vec(a);u,v,w=vec(b)
    return tuple(finite(q)for q in (y*w-z*v,z*u-x*w,x*v-y*u))
def length(a):return finite(math.hypot(*vec(a)))
def unit(a):
    a=vec(a);m=max(abs(x)for x in a)
    if m==0:raise ValueError('zero vector has no direction')
    scaled=tuple(x/m for x in a)
    denominator=math.hypot(*scaled)
    return tuple(x/denominator for x in scaled)
def angle(a,b):
    u,v=unit(a),unit(b)
    return math.atan2(length(cross(u,v)),dot(u,v))
def project(a,onto):
    axis=unit(onto)
    return scale(axis,dot(a,axis))
def reflect(incident,normal):
    # This convenience wrapper normalizes N; GLSL reflect itself expects unit N.
    n=unit(normal);i=vec(incident)
    return sub(i,scale(n,finite(2*dot(i,n))))
def refract(incident,normal,eta):
    # Geometric ray model; N faces the incident medium, eta=n_incident/n_transmit.
    eta=float(eta)
    if not math.isfinite(eta)or eta<=0:raise ValueError('positive finite index ratio required')
    i,n=unit(incident),unit(normal)
    cosine=max(-1.0,min(1.0,dot(n,i)))
    k=finite(1-eta*eta*(1-cosine*cosine))
    if k<0:return None # Deliberate domain result; GLSL refract returns zero vector.
    return sub(scale(i,eta),scale(n,eta*cosine+math.sqrt(k)))
def triangle_normal(a,b,c,*,min_sine=1e-12):
    if not math.isfinite(min_sine)or not 0<=min_sine<1:raise ValueError('dimensionless sine tolerance in [0,1) required')
    u,v=unit(sub(b,a)),unit(sub(c,a))
    normal=cross(u,v)
    if length(normal)<=min_sine:raise ValueError('degenerate or angularly unresolved triangle')
    return unit(normal)
def triangle_area(a,b,c):return finite(length(cross(sub(b,a),sub(c,a)))*0.5)
def ray_plane(origin,direction,normal,offset,*,parallel_tolerance=1e-12):
    # Plane n.p=offset; ray o+t*d, t>=0. Unit d is not required.
    o,d,n=vec(origin),vec(direction),vec(normal);offset=float(offset)
    if not math.isfinite(offset):raise ValueError('finite plane offset required')
    if not math.isfinite(parallel_tolerance)or not 0<=parallel_tolerance<1:
        raise ValueError('dimensionless parallel tolerance in [0,1) required')
    if abs(dot(unit(n),unit(d)))<=parallel_tolerance:return None
    denominator=dot(n,d)
    if denominator==0:raise OverflowError('nonparallel denominator underflowed')
    t=finite(finite(offset-dot(n,o))/denominator)
    if t<0:return None
    return t,add(o,scale(d,t))
@dataclass(frozen=True)
class FramedVector:
    frame:str
    value:Vec3

def framed_dot(a:FramedVector,b:FramedVector):
    if a.frame!=b.frame:raise ValueError('convert to one frame before taking dot product')
    return dot(a.value,b.value)
