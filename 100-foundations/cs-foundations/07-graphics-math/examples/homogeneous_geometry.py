"""Finite homogeneous-coordinate diagnostics, not a full rasterizer.
Clipper handles a convex polygon's positions only and six fixed volume planes.
No varying interpolation, fill rule, guard band, depth clamp or hardware model.
"""
import math
from matrix_geometry import apply,inverse

def homogeneous(v):
    v=tuple(map(float,v))
    if len(v)!=4 or not all(map(math.isfinite,v)) or not any(v):
        raise ValueError('finite nonzero homogeneous representative required')
    return v

def cartesian(h):
    h=homogeneous(h)
    if h[3]==0:raise ValueError('ideal point has no finite Cartesian chart coordinate')
    result=tuple(x/h[3] for x in h[:3])
    if not all(map(math.isfinite,result)):raise ValueError('unrepresentable chart coordinate')
    return result

def planes(depth='negative_one_to_one'):
    side=((1,0,0,1),(-1,0,0,1),(0,1,0,1),(0,-1,0,1))
    if depth=='negative_one_to_one':return side+((0,0,1,1),(0,0,-1,1))
    if depth=='zero_to_one':return side+((0,0,1,0),(0,0,-1,1))
    raise ValueError('unknown depth convention')

def evaluate(plane,h):
    result=math.fsum(a*b for a,b in zip(plane,h))
    if not math.isfinite(result):raise ValueError('unrepresentable plane evaluation')
    return result

def inside(h,depth='negative_one_to_one'):
    h=homogeneous(h)
    return all(evaluate(p,h)>=0 for p in planes(depth))

def clip_polygon(vertices,depth='negative_one_to_one'):
    result=[homogeneous(v) for v in vertices]
    if len(result)<3:raise ValueError('convex polygon with at least three vertices required')
    for plane in planes(depth):
        if not result:break
        clipped=[];previous=result[-1];dp=evaluate(plane,previous)
        for current in result:
            dc=evaluate(plane,current)
            if (dp>=0)!=(dc>=0):
                # Boundary satisfies (1-t)*dp+t*dc=0.
                denominator=dp-dc
                if not math.isfinite(denominator):raise ValueError('unrepresentable clipping denominator')
                t=dp/denominator
                hit=tuple((1-t)*a+t*b for a,b in zip(previous,current))
                clipped.append(homogeneous(hit))
            if dc>=0:clipped.append(current)
            previous,dp=current,dc
        result=clipped
    return result

def viewport(ndc,width,height,origin='top_left',depth='negative_one_to_one'):
    ndc=tuple(map(float,ndc))
    if len(ndc)!=3 or not all(map(math.isfinite,ndc)):
        raise ValueError('finite NDC required')
    if not math.isfinite(width) or not math.isfinite(height) or width<=0 or height<=0:
        raise ValueError('positive finite viewport dimensions required')
    x=(ndc[0]*.5+.5)*width;y=(ndc[1]*.5+.5)*height
    if origin=='top_left':y=(.5-ndc[1]*.5)*height
    elif origin!='bottom_left':raise ValueError('unknown viewport origin')
    if depth=='negative_one_to_one':z=ndc[2]*.5+.5
    elif depth=='zero_to_one':z=ndc[2]
    else:raise ValueError('unknown depth convention')
    result=(x,y,z)
    if not all(map(math.isfinite,result)):raise ValueError('unrepresentable viewport result')
    return result

def perspective_scalar(lambdas,clip_ws,values):
    """Smooth scalar varying from screen barycentrics and positive clip w.
    A common reciprocal scale cancels; it avoids direct overflow of 1/w.
    """
    lambdas,clip_ws,values=[tuple(map(float,v)) for v in (lambdas,clip_ws,values)]
    if not lambdas or len(lambdas)!=len(clip_ws) or len(lambdas)!=len(values):
        raise ValueError('matching nonempty interpolation inputs required')
    if not all(math.isfinite(v) for row in (lambdas,clip_ws,values) for v in row):
        raise ValueError('finite interpolation inputs required')
    if any(v<0 for v in lambdas) or not math.isclose(math.fsum(lambdas),1,abs_tol=1e-12):
        raise ValueError('nonnegative barycentrics summing to one required')
    if any(w<=0 for w in clip_ws):raise ValueError('positive clip w required')
    common=min(clip_ws);weights=tuple(l*(common/w) for l,w in zip(lambdas,clip_ws));den=math.fsum(weights)
    if den==0:raise ValueError('underflowed interpolation denominator')
    result=math.fsum((w/den)*a for w,a in zip(weights,values))
    if not math.isfinite(result):raise ValueError('unrepresentable interpolation result')
    return result

def unproject(ndc,clip_from_world):
    ndc=tuple(ndc)
    if len(ndc)!=3:raise ValueError('three NDC components required')
    return cartesian(apply(inverse(clip_from_world),(*ndc,1)))
