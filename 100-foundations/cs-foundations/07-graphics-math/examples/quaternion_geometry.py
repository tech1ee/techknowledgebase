"""Explicit scalar-first (w,x,y,z), Hamilton, active RH rotations.
This Python tuple order differs from kotlin-math1.8/ARCore/glTF XYZW.
Interpolation normalizes finite nonzero inputs and chooses a shortest lift.
"""
import math,struct
from vector_geometry import unit,dot,cross,length
from matrix_geometry import matrix

def quaternion(q):
    q=tuple(map(float,q))
    if len(q)!=4 or not all(map(math.isfinite,q)):raise ValueError('four finite quaternion components required')
    return q

def normalized(q):
    q=quaternion(q);m=max(map(abs,q))
    if m==0:raise ValueError('zero quaternion has no orientation')
    scaled=tuple(x/m for x in q);n=math.hypot(*scaled)
    return tuple(x/n for x in scaled)

def conjugate(q):
    w,x,y,z=quaternion(q);return (w,-x,-y,-z)

def product(a,b):
    w,x,y,z=quaternion(a);v,i,j,k=quaternion(b)
    return quaternion((math.fsum((w*v,-x*i,-y*j,-z*k)),math.fsum((w*i,x*v,y*k,-z*j)),math.fsum((w*j,-x*k,y*v,z*i)),math.fsum((w*k,x*j,-y*i,z*v))))

def axis_angle(axis,radians):
    if not math.isfinite(radians):raise ValueError('finite angle required')
    a=unit(axis);s=math.sin(radians/2)
    return (math.cos(radians/2),*(s*x for x in a))

def rotate(q,v):
    q=normalized(q);v=tuple(map(float,v))
    if len(v)!=3 or not all(map(math.isfinite,v)):raise ValueError('finite3-vector required')
    return product(product(q,(0,*v)),conjugate(q))[1:]

def rotation_matrix(q):
    w,x,y,z=normalized(q)
    return matrix(((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),0),
                   (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),0),
                   (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y),0),(0,0,0,1)))

def shortest_pair(a,b,t):
    if not math.isfinite(t) or not 0<=t<=1:raise ValueError('interpolation t must be in [0,1]')
    a,b=normalized(a),normalized(b);d=math.fsum(x*y for x,y in zip(a,b))
    if d<0:b=tuple(-x for x in b);d=-d
    return a,b,min(1,max(0,d))

def nlerp(a,b,t):
    a,b,_=shortest_pair(a,b,t)
    return normalized(tuple((1-t)*x+t*y for x,y in zip(a,b)))

def slerp(a,b,t):
    a,b,d=shortest_pair(a,b,t)
    if d>.9995:return nlerp(a,b,t) # Declared small-angle approximation.
    omega=math.acos(d);den=math.sin(omega)
    return normalized(tuple((math.sin((1-t)*omega)*x+math.sin(t*omega)*y)/den for x,y in zip(a,b)))

def angular_distance(a,b):
    relative=normalized(product(conjugate(normalized(a)),normalized(b)))
    return 2*math.atan2(math.hypot(*relative[1:]),abs(relative[0]))

def from_to(a,b):
    a,b=unit(a),unit(b);d=max(-1,min(1,dot(a,b)))
    if d< -1+1e-12:
        # Least-aligned canonical axis supplies a deterministic perpendicular.
        index=min(range(3),key=lambda i:abs(a[i]));basis=tuple(float(i==index)for i in range(3))
        return axis_angle(cross(a,basis),math.pi)
    return normalized((1+d,*cross(a,b)))

def advance(q,omega,dt,frame='world'):
    q=normalized(q);omega=tuple(map(float,omega))
    if len(omega)!=3 or not all(map(math.isfinite,omega))or not math.isfinite(dt)or dt<0:raise ValueError('finite angular velocity and nonnegative time required')
    if frame not in ('world','body'):raise ValueError('world or body frame required')
    speed=length(omega)
    if speed==0:return q
    delta=axis_angle(omega,speed*dt)
    return normalized(product(delta,q)if frame=='world'else product(q,delta))

def encode_smallest_three(q):
    """Omit largest-magnitude component, keep three signed16 values.
    Pedagogical7-byte wire format: one index byte +3big-endian int16.
    Not a claim about any engine's binary format.
    """
    q=normalized(q);index=max(range(4),key=lambda i:abs(q[i]))
    if q[index]<0:q=tuple(-x for x in q)
    kept=[round(x*32767*math.sqrt(2))for i,x in enumerate(q)if i!=index]
    return struct.pack('>B3h',index,*kept)

def decode_smallest_three(data):
    if len(data)!=7:raise ValueError('seven bytes required')
    index,*values=struct.unpack('>B3h',data)
    if index>3 or any(abs(v)>32767 for v in values):raise ValueError('invalid index or component')
    kept=[v/(32767*math.sqrt(2))for v in values];s=math.fsum(x*x for x in kept)
    if s>1:raise ValueError('invalid reconstructed squared component')
    q=kept[:];q.insert(index,math.sqrt(1-s));return normalized(q)
