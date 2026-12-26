"""Exact rational geometry; reference regions/circles prioritize explicit contracts."""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cmp_to_key
from itertools import combinations
from math import atan2, hypot, isfinite


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (int, F)):
        raise TypeError('use int or Fraction; choose a float input model explicitly')
    return F(value)


@dataclass(frozen=True, order=True)
class Point:
    x: F
    y: F

    def __post_init__(self):
        object.__setattr__(self, 'x', rational(self.x))
        object.__setattr__(self, 'y', rational(self.y))

    def __add__(self, other):
        return Point(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Point(self.x - other.x, self.y - other.y)

    def scale(self, factor):
        factor = rational(factor)
        return Point(self.x * factor, self.y * factor)


def dot(a, b):
    return a.x * b.x + a.y * b.y


def cross(a, b):
    return a.x * b.y - a.y * b.x


def turn(a, b, c):
    return cross(b - a, c - a)


def distance2(a, b):
    return dot(a - b, a - b)


def angle(a, b):
    """Approximate signed angle of finite, nonzero float-coordinate vectors."""
    if not all(isfinite(x) for x in (*a, *b)):
        raise ValueError('finite coordinates required')
    na, nb = hypot(*a), hypot(*b)
    if not 0 < na < float('inf') or not 0 < nb < float('inf'):
        raise ValueError('finite nonzero vector norms required')
    ax, ay = a[0] / na, a[1] / na
    bx, by = b[0] / nb, b[1] / nb
    return atan2(ax * by - ay * bx, ax * bx + ay * by)


def on_segment(a, b, p):
    return turn(a, b, p) == 0 and min(a.x,b.x) <= p.x <= max(a.x,b.x) and min(a.y,b.y) <= p.y <= max(a.y,b.y)


@dataclass(frozen=True)
class Intersection:
    kind: str
    points: tuple = ()


def intersect(a, b, c, d):
    """Closed segments: empty, one point, or a nonzero overlap segment."""
    r, s = b - a, d - c
    denominator = cross(r, s)
    if denominator:
        t = cross(c - a, s) / denominator
        u = cross(c - a, r) / denominator
        if 0 <= t <= 1 and 0 <= u <= 1:
            return Intersection('point', (a + r.scale(t),))
        return Intersection('empty')
    shared = sorted({p for p in (a,b,c,d) if on_segment(a,b,p) and on_segment(c,d,p)})
    if not shared:
        return Intersection('empty')
    if len(shared) == 1:
        return Intersection('point', (shared[0],))
    return Intersection('overlap', (shared[0], shared[-1]))


def vertices(points):
    p = tuple(points)
    return p[:-1] if len(p) > 1 and p[0] == p[-1] else p


def edges(points):
    p = vertices(points)
    return tuple(zip(p, p[1:] + p[:1]))


def twice_area(points):
    """Algebraic signed area of a closed walk, including its closing edge."""
    return sum((cross(a,b) for a,b in edges(points)), F(0))


def locate_walk(points, q, rule='nonzero'):
    if rule not in ('nonzero', 'evenodd'):
        raise ValueError('unknown fill rule')
    winding = 0
    for a,b in edges(points):
        if on_segment(a,b,q):
            return 'boundary'
        if a.y <= q.y < b.y and turn(a,b,q) > 0:
            winding += 1
        elif b.y <= q.y < a.y and turn(a,b,q) < 0:
            winding -= 1
    inside = winding != 0 if rule == 'nonzero' else winding % 2 != 0
    return 'inside' if inside else 'outside'


class SimplePolygon:
    """Validate once in O(n²); then area, convexity and location take O(n)."""
    def __init__(self, points):
        self.points = vertices(points)
        n = len(self.points)
        if n < 3 or len(set(self.points)) != n or twice_area(self.points) == 0:
            raise ValueError('a polygon needs distinct vertices and nonzero area')
        e = edges(self.points)
        for i,(a,b) in enumerate(e):
            for j in range(i+1,n):
                hit = intersect(a,b,*e[j])
                adjacent = j == i+1 or (i == 0 and j == n-1)
                if adjacent:
                    common = set((a,b)) & set(e[j])
                    if hit.kind != 'point' or set(hit.points) != common:
                        raise ValueError('adjacent edges must meet only at their shared vertex')
                elif hit.kind != 'empty':
                    raise ValueError('nonadjacent edges intersect')

    def area(self):
        return abs(twice_area(self.points)) / 2

    def locate(self, q):
        return locate_walk(self.points, q)

    def convex(self):
        p = self.points
        signs = {1 if z > 0 else -1 for i in range(len(p)) if (z := turn(p[i-1],p[i],p[(i+1)%len(p)]))}
        return len(signs) == 1


def hull(points, keep_collinear=False):
    p = sorted(set(points))
    if len(p) <= 2:
        return tuple(p)
    if all(turn(p[0],p[-1],q) == 0 for q in p):
        return tuple(p if keep_collinear else [p[0],p[-1]])
    def chain(order):
        answer = []
        for q in order:
            while len(answer) >= 2:
                z = turn(answer[-2],answer[-1],q)
                if z > 0 or (keep_collinear and z == 0):
                    break
                answer.pop()
            answer.append(q)
        return answer
    return tuple(chain(p)[:-1] + chain(reversed(p))[:-1])


def graham(points):
    p = set(points)
    if len(p) <= 2:
        return tuple(sorted(p))
    anchor = min(p, key=lambda q:(q.y,q.x))
    def compare(a,b):
        z = turn(anchor,a,b)
        if z:
            return -1 if z > 0 else 1
        da,db = distance2(anchor,a),distance2(anchor,b)
        return (da > db) - (da < db)
    stack = [anchor]
    for q in sorted(p-{anchor}, key=cmp_to_key(compare)):
        while len(stack) >= 2 and turn(stack[-2],stack[-1],q) <= 0:
            stack.pop()
        stack.append(q)
    # Both algorithms return CCW from the lexicographically smallest vertex.
    start = stack.index(min(stack))
    return tuple(stack[start:] + stack[:start])


def calipers(points):
    """Return (diameter², minimum width²), or None for no points.

    Hull construction costs O(n log n); the antipodal scan is O(h).
    """
    p = hull(points)
    n = len(p)
    if not n:
        return None
    if n == 1:
        return F(0),F(0)
    if n == 2:
        return distance2(*p),F(0)
    j = 1
    diameter = F(0)
    width = None
    for i in range(n):
        k = (i+1)%n
        while turn(p[i],p[k],p[(j+1)%n]) > turn(p[i],p[k],p[j]):
            j = (j+1)%n
        height = turn(p[i],p[k],p[j])
        w = height*height / distance2(p[i],p[k])
        width = w if width is None else min(width,w)
        candidates = [j]
        if turn(p[i],p[k],p[(j+1)%n]) == height:
            candidates.append((j+1)%n)
        for q in candidates:
            diameter = max(diameter,distance2(p[i],p[q]),distance2(p[k],p[q]))
    return diameter,width


@dataclass(frozen=True)
class HalfPlane:
    a: F
    b: F
    c: F

    def __post_init__(self):
        for name in ('a','b','c'):
            object.__setattr__(self,name,rational(getattr(self,name)))

    def contains(self,p):
        return self.a*p.x + self.b*p.y + self.c <= 0


@dataclass(frozen=True)
class Region:
    kind: str
    witness: Point | None = None
    vertices: tuple = ()
    recession: Point | None = None


def halfplanes(constraints):
    """Exact O(m³) reference: no artificial bounding box or epsilon."""
    planes = tuple(constraints)
    lower,upper,x_constraints = [],[],[]
    for h in planes:
        if h.b:
            (upper if h.b > 0 else lower).append((-h.a/h.b,-h.c/h.b))
        else:
            x_constraints.append((h.a,h.c))
    for s,t in lower:
        for u,v in upper:
            x_constraints.append((s-u,t-v))
    lo,hi = None,None
    for a,c in x_constraints:
        if not a:
            if c > 0:
                return Region('empty')
        elif a > 0:
            hi = -c/a if hi is None else min(hi,-c/a)
        else:
            lo = -c/a if lo is None else max(lo,-c/a)
    if lo is not None and hi is not None and lo > hi:
        return Region('empty')
    x = max(F(0),lo) if lo is not None else F(0)
    x = min(x,hi) if hi is not None else x
    low = max((s*x+t for s,t in lower),default=None)
    high = min((s*x+t for s,t in upper),default=None)
    y = max(F(0),low) if low is not None else F(0)
    y = min(y,high) if high is not None else y
    witness = Point(x,y)
    assert all(h.contains(witness) for h in planes)
    corners = []
    for h,k in combinations(planes,2):
        d = h.a*k.b-k.a*h.b
        if d:
            p = Point((h.b*k.c-k.b*h.c)/d,(h.c*k.a-k.c*h.a)/d)
            if all(g.contains(p) for g in planes):
                corners.append(p)
    directions = [Point(1,0),Point(-1,0),Point(0,1),Point(0,-1)]
    for h in planes:
        if h.a or h.b:
            directions.extend((Point(-h.b,h.a),Point(h.b,-h.a)))
    recession = next((d for d in directions if all(h.a*d.x+h.b*d.y <= 0 for h in planes)),None)
    return Region('unbounded' if recession else 'bounded',witness,hull(corners),recession)


@dataclass(frozen=True)
class Circle:
    center: Point
    radius2: F

    def contains(self,p):
        return distance2(self.center,p) <= self.radius2


def diameter_circle(a,b):
    center = (a+b).scale(F(1,2))
    return Circle(center,distance2(center,a))


def circumcircle(a,b,c):
    u,v = b-a,c-a
    determinant = 2*cross(u,v)
    if not determinant:
        return None
    uu,vv = dot(u,u),dot(v,v)
    offset = Point((uu*v.y-vv*u.y)/determinant,(u.x*vv-v.x*uu)/determinant)
    center = a+offset
    return Circle(center,distance2(center,a))


def enclosing_circle(points):
    """Exact exhaustive support enumeration, O(n⁴); a small-input reference."""
    p = tuple(sorted(set(points)))
    if not p:
        return None
    best = None
    def consider(c):
        nonlocal best
        if c is not None and (best is None or c.radius2 < best.radius2) and all(c.contains(q) for q in p):
            best = c
    for a in p:
        consider(Circle(a,F(0)))
    for a,b in combinations(p,2):
        consider(diameter_circle(a,b))
    for a,b,c in combinations(p,3):
        consider(circumcircle(a,b,c))
    assert best is not None
    return best


def welzl_circle(points, seed=0):
    """Randomized Welzl recursion evaluated with an explicit continuation stack.

    Expected O(n) geometric operations for a uniform random permutation in 2D;
    exact rational bit costs are additional. Seed controls only the local shuffle.
    """
    from random import Random
    p = list(points)
    Random(seed).shuffle(p)
    stack = [('enter',len(p),())]
    result = None
    while stack:
        action,n,boundary = stack.pop()
        if action == 'enter':
            if n == 0 or len(boundary) == 3:
                result = enclosing_circle(boundary)
            else:
                stack.append(('resume',n,boundary))
                stack.append(('enter',n-1,boundary))
        elif result is None or not result.contains(p[n-1]):
            stack.append(('enter',n-1,boundary+(p[n-1],)))
    return result


def circle_certificate(points,c):
    p = tuple(points)
    if not p:
        return c is None
    if c is None or not all(c.contains(q) for q in p):
        return False
    boundary = hull(q for q in p if distance2(q,c.center) == c.radius2)
    if len(boundary) == 1:
        return c.center == boundary[0]
    if len(boundary) == 2:
        return on_segment(*boundary,c.center)
    return len(boundary) >= 3 and locate_walk(boundary,c.center) != 'outside'


if __name__ == '__main__':
    p = [Point(0,0),Point(4,0),Point(4,2),Point(0,2)]
    assert SimplePolygon(p).area() == 8
    assert intersect(Point(0,0),Point(3,3),Point(0,2),Point(3,0)).points == (Point(F(6,5),F(6,5)),)
    assert calipers(p) == (20,4)
    assert halfplanes([HalfPlane(-1,0,0),HalfPlane(1,0,-1)]).kind == 'unbounded'
    c = enclosing_circle(p)
    assert c.radius2 == 5
    assert circle_certificate(p,c)
    print('Six exact geometry assertions passed')
