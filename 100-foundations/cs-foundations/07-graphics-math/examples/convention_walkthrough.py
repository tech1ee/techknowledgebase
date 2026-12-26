"""An explicit point walkthrough, not a general matrix library or GPU clipper.
Right-handed view, camera looks along -Z, vertical FOV90deg, GL -w..w depth.
Column-vector mathematical convention; no flattened storage convention implied.
"""
import math

def translate(value,offset):
    x,y,z,w=value;dx,dy,dz=offset
    return (x+dx*w,y+dy*w,z+dz*w,w)

def project_gl90(eye,*,aspect=4/3,near=1.0,far=9.0):
    if not all(math.isfinite(x)for x in (*eye,aspect,near,far)):
        raise ValueError('finite values required')
    if aspect<=0 or not 0<near<far:raise ValueError('positive aspect and 0 < near < far required')
    x,y,z,w=eye
    result=(x/aspect,y,-(far+near)/(far-near)*z-2*far*near/(far-near)*w,-z)
    if not all(math.isfinite(a)for a in result):raise ValueError("projection result outside finite range")
    return result

def inside_gl_point(clip):
    x,y,z,w=clip
    return all(math.isfinite(a)for a in clip)and w>0 and all(-w<=a<=w for a in (x,y,z))

def perspective_divide(clip):
    x,y,z,w=clip
    if not all(math.isfinite(a)for a in clip)or w<=0:
        raise ValueError('this front-point walkthrough requires positive finite w')
    result=(x/w,y/w,z/w)
    if not all(math.isfinite(a)for a in result):raise ValueError("division result outside finite range")
    return result

def window_xy(ndc,width=800,height=600):
    if not all(math.isfinite(a)for a in (*ndc,width,height))or width<=0 or height<=0:
        raise ValueError('finite coordinates and positive finite viewport extent required')
    result=((ndc[0]*0.5+0.5)*width,(ndc[1]*0.5+0.5)*height)
    if not all(math.isfinite(a)for a in result):raise ValueError("window result outside finite range")
    return result

def walkthrough():
    local=(1.0,1.0,-2.0,1.0)
    world=translate(local,(1,0,0))
    eye=translate(world,(-1,0,0)) # inverse of camera's +X translation
    clip=project_gl90(eye)
    assert inside_gl_point(clip)
    ndc=perspective_divide(clip)
    return {'local':local,'world':world,'eye':eye,'clip':clip,'ndc':ndc,'window_bottom_left':window_xy(ndc)}

if __name__=='__main__':
    import json
    print(json.dumps(walkthrough(),indent=2))
