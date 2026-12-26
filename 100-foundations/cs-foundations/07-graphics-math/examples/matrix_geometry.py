"""Finite 4x4 column-vector teaching algebra; tuples store explicit rows.
Not a production decomposition library or robust exact geometric predicate.
"""
import math
from vector_geometry import unit, cross, dot, sub

def matrix(rows):
    rows=tuple(tuple(float(x) for x in row) for row in rows)
    if len(rows)!=4 or any(len(r)!=4 for r in rows):
        raise ValueError('four rows of four components required')
    if not all(math.isfinite(x) for r in rows for x in r):
        raise ValueError('finite matrix required')
    return rows

def identity():
    return matrix(tuple(tuple(float(i==j) for j in range(4)) for i in range(4)))

def multiply(a,b):
    a,b=matrix(a),matrix(b)
    return matrix(tuple(tuple(math.fsum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)) for i in range(4)))

def apply(m,v):
    m=matrix(m);v=tuple(map(float,v))
    if len(v)!=4 or not all(map(math.isfinite,v)):
        raise ValueError('finite four-component value required')
    result=tuple(math.fsum(row[k]*v[k] for k in range(4)) for row in m)
    if not all(map(math.isfinite,result)):
        raise ValueError('unrepresentable result')
    return result

def transpose(m):
    return matrix(zip(*matrix(m)))

def translation(x,y,z):
    return matrix(((1,0,0,x),(0,1,0,y),(0,0,1,z),(0,0,0,1)))

def scale(x,y,z):
    return matrix(((x,0,0,0),(0,y,0,0),(0,0,z,0),(0,0,0,1)))

def rotation_y(radians):
    if not math.isfinite(radians):raise ValueError('finite angle required')
    c,s=math.cos(radians),math.sin(radians)
    return matrix(((c,0,s,0),(0,1,0,0),(-s,0,c,0),(0,0,0,1)))

def pack(m,order='column'):
    m=matrix(m)
    if order=='column':return tuple(m[r][c] for c in range(4) for r in range(4))
    if order=='row':return tuple(x for row in m for x in row)
    raise ValueError('row or column order required')

def unpack(values,order='column'):
    values=tuple(values)
    if len(values)!=16:raise ValueError('16 values required')
    if order=='column':return matrix(tuple(tuple(values[4*c+r] for c in range(4)) for r in range(4)))
    if order=='row':return matrix(tuple(values[4*r:4*r+4] for r in range(4)))
    raise ValueError('row or column order required')

def inverse(m):
    """Gauss-Jordan with scaled partial pivoting and exact-zero rejection.
    Does NOT certify conditioning. Finite intermediate/result checks are separate.
    """
    m=matrix(m);a=[list(row)+list(irow) for row,irow in zip(m,identity())]
    scales=[max(map(abs,row)) for row in m]
    if any(s==0 for s in scales):raise ValueError('singular matrix')
    for col in range(4):
        pivot=max(range(col,4),key=lambda r:abs(a[r][col])/scales[r])
        if a[pivot][col]==0:raise ValueError('singular matrix')
        a[col],a[pivot]=a[pivot],a[col];scales[col],scales[pivot]=scales[pivot],scales[col]
        divisor=a[col][col];a[col]=[x/divisor for x in a[col]]
        for r in range(4):
            if r!=col:
                factor=a[r][col];a[r]=[x-factor*y for x,y in zip(a[r],a[col])]
        if not all(math.isfinite(x) for row in a for x in row):raise ValueError('unrepresentable inverse calculation')
    return matrix(tuple(row[4:] for row in a))

def normal_matrix(m):
    m=matrix(m)
    if m[3]!=(0,0,0,1):raise ValueError('affine matrix required')
    linear=matrix(tuple(tuple(m[i][j] if i<3 and j<3 else float(i==j) for j in range(4)) for i in range(4)))
    return transpose(inverse(linear))

def look_at(eye,target,up):
    """World-to-camera; right-handed, camera looks along negative Z."""
    f=unit(sub(target,eye));r=unit(cross(f,unit(up)));u=cross(r,f)
    return matrix(((*r,-dot(r,eye)),(*u,-dot(u,eye)),(*(-x for x in f),dot(f,eye)),(0,0,0,1)))

if __name__=='__main__':
    m=multiply(translation(2,0,3),multiply(rotation_y(math.pi/4),scale(1.2,1.2,1.2)))
    p=(.5,.8,0,1);q=apply(m,p)
    print('world point:',q)
    assert all(math.isclose(a,b,abs_tol=1e-12) for a,b in zip(apply(inverse(m),q),p))
    assert unpack(pack(m))==m
    assert apply(translation(2,0,3),(1,0,0,0))==(1,0,0,0)
