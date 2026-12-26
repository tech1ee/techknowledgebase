"""Bounded enumeration and independent geometric certificates."""
import unittest
from fractions import Fraction as F
from itertools import combinations, product
from math import pi
from geometry_models import *

GRID = tuple(Point(x,y) for x in range(3) for y in range(3))

def subsets(p):
    for mask in range(1 << len(p)):
        yield tuple(q for i,q in enumerate(p) if mask >> i & 1)

def direct_hit(a,b,c,d):
    # Independent supporting-line equation and interval clipping oracle.
    if a == b:
        return Intersection('point',(a,)) if on_segment(c,d,a) else Intersection('empty')
    if c == d:
        return Intersection('point',(c,)) if on_segment(a,b,c) else Intersection('empty')
    A,B,C = a.y-b.y,b.x-a.x,a.x*b.y-b.x*a.y
    D,E,G = c.y-d.y,d.x-c.x,c.x*d.y-d.x*c.y
    det = A*E-D*B
    if det:
        q = Point((B*G-E*C)/det,(C*D-G*A)/det)
        good = all(min(u.x,v.x)<=q.x<=max(u.x,v.x) and min(u.y,v.y)<=q.y<=max(u.y,v.y) for u,v in ((a,b),(c,d)))
        return Intersection('point',(q,)) if good else Intersection('empty')
    if A*c.x+B*c.y+C:
        return Intersection('empty')
    lo,hi = max(min(a,b),min(c,d)),min(max(a,b),max(c,d))
    if lo > hi:
        return Intersection('empty')
    return Intersection('point',(lo,)) if lo == hi else Intersection('overlap',(lo,hi))

class GeometryChecks(unittest.TestCase):
    def test_01_rational_input_contract(self):
        for v in (True,0.1,'1'):
            with self.assertRaises(TypeError):Point(v,0)
        self.assertEqual(Point(F(1,3),0).x,F(1,3))
    def test_02_vector_identities(self):
        for a,b in product(GRID,repeat=2):
            self.assertEqual(cross(a,b),-cross(b,a))
            self.assertEqual(dot(a-b,a-b),distance2(a,b))
    def test_03_signed_angle(self):
        self.assertAlmostEqual(angle((1.,0.),(0.,1.)),pi/2)
        self.assertAlmostEqual(angle((0.,1.),(1.,0.)),-pi/2)
        self.assertAlmostEqual(angle((1e300,0.),(0.,1e300)),pi/2)
    def test_04_angle_rejects_zero_nonfinite(self):
        for v in ((0.,0.),(float('inf'),1.),(float('nan'),0.)):
            with self.assertRaises(ValueError):angle(v,(1.,0.))
    def test_05_big_integer_orientation(self):
        n=10**100
        self.assertEqual(turn(Point(0,0),Point(n,1),Point(n-1,1)),1)
    def test_06_all_grid_segments_against_line_equations(self):
        for a,b,c,d in product(GRID,repeat=4):
            self.assertEqual(intersect(a,b,c,d),direct_hit(a,b,c,d))
    def test_07_nonintegral_intersection(self):
        self.assertEqual(intersect(Point(0,0),Point(3,3),Point(0,2),Point(3,0)).points,(Point(F(6,5),F(6,5)),))
    def test_08_overlap_has_two_endpoints(self):
        self.assertEqual(intersect(Point(0,0),Point(4,0),Point(2,0),Point(7,0)),Intersection('overlap',(Point(2,0),Point(4,0))))
    def test_09_zero_length_segments(self):
        a=Point(1,1)
        self.assertEqual(intersect(a,a,a,a),Intersection('point',(a,)))
        self.assertEqual(intersect(a,a,Point(2,2),Point(3,3)).kind,'empty')
    def test_10_shoelace_closing_edge_and_reversal(self):
        p=(Point(2,1),Point(5,1),Point(2,3))
        self.assertEqual(twice_area(p),6)
        self.assertEqual(twice_area(p[::-1]),-6)
        self.assertEqual(twice_area(p+(p[0],)),6)
    def test_11_polygon_area_and_boundary(self):
        p=SimplePolygon([Point(0,0),Point(4,0),Point(4,2),Point(0,2)])
        self.assertEqual((p.area(),p.locate(Point(2,1)),p.locate(Point(0,1)),p.locate(Point(9,1))),(8,'inside','boundary','outside'))
    def test_12_concavity_and_reflex_point(self):
        p=SimplePolygon([Point(0,0),Point(4,0),Point(4,4),Point(2,2),Point(0,4)])
        self.assertFalse(p.convex()); self.assertEqual(p.locate(Point(2,3)),'outside')
    def test_13_reject_crossing_and_backtracking(self):
        for p in ((Point(0,0),Point(3,3),Point(0,3),Point(3,0)),(Point(0,0),Point(3,0),Point(1,0),Point(0,2))):
            with self.assertRaises(ValueError):SimplePolygon(p)
    def test_14_reject_degenerate_polygon(self):
        for p in ([],[Point(0,0)],list(GRID[:3])):
            with self.assertRaises(ValueError):SimplePolygon(p)
    def test_15_fill_rules_are_distinct(self):
        square=(Point(0,0),Point(2,0),Point(2,2),Point(0,2))
        self.assertEqual(locate_walk(square*2,Point(1,1),'nonzero'),'inside')
        self.assertEqual(locate_walk(square*2,Point(1,1),'evenodd'),'outside')
    def test_16_halfopen_vertex_ray(self):
        p=(Point(0,0),Point(2,1),Point(0,2))
        self.assertEqual(locate_walk(p,Point(1,1)),'inside')
        self.assertEqual(locate_walk(p,Point(3,1)),'outside')
    def test_17_hull_all_subsets_two_algorithms(self):
        for p in subsets(GRID):
            h=hull(p)
            self.assertEqual(h,graham(p))
            if len(h)>=3:
                self.assertTrue(all(turn(h[i-1],h[i],h[(i+1)%len(h)])>0 for i in range(len(h))))
                self.assertTrue(all(locate_walk(h,q)!='outside' for q in p))
    def test_18_hull_keeps_boundary_once(self):
        h=hull(GRID,True)
        self.assertEqual(len(h),8);self.assertEqual(len(set(h)),8)
        self.assertNotIn(Point(1,1),h)
    def test_19_hull_collinear_and_duplicates(self):
        p=[Point(i,2*i)for i in range(5)]
        self.assertEqual(hull(p+p),tuple((p[0],p[-1])))
        self.assertEqual(hull(p+p,True),tuple(p))
    def test_20_calipers_against_all_pairs_edges(self):
        for p in subsets(GRID):
            h=hull(p);result=calipers(p)
            if not h:self.assertIsNone(result);continue
            d=max(distance2(a,b)for a,b in product(h,repeat=2))
            w=min((max(turn(a,b,q)**2 for q in h)/distance2(a,b) for a,b in edges(h) if a!=b),default=F(0))
            self.assertEqual(result,(d,w))
    def test_21_calipers_rectangle_ties(self):
        self.assertEqual(calipers([Point(0,0),Point(4,0),Point(4,2),Point(0,2)]),(20,4))
    def test_22_whole_plane_and_zero_constraints(self):
        for hs in ([],[HalfPlane(0,0,-2)]):
            r=halfplanes(hs);self.assertEqual(r.kind,'unbounded');self.assertEqual(r.vertices,())
        self.assertEqual(halfplanes([HalfPlane(0,0,1)]).kind,'empty')
    def test_23_parallel_strip_not_empty(self):
        hs=[HalfPlane(-1,0,0),HalfPlane(1,0,-1)]
        r=halfplanes(hs);self.assertEqual(r.kind,'unbounded');self.assertEqual(r.vertices,())
        self.assertEqual(r.recession.x,0)
    def test_24_incompatible_constraints(self):
        self.assertEqual(halfplanes([HalfPlane(1,0,0),HalfPlane(-1,0,1)]).kind,'empty')
        self.assertEqual(halfplanes([HalfPlane(1,1,0),HalfPlane(-1,-1,1)]).kind,'empty')
    def test_25_bounded_square_and_scaled_inequalities(self):
        hs=[HalfPlane(1,0,-2),HalfPlane(-1,0,0),HalfPlane(0,1,-2),HalfPlane(0,-1,0)]
        r=halfplanes(hs)
        self.assertEqual((r.kind,len(r.vertices)),('bounded',4));self.assertEqual(SimplePolygon(r.vertices).area(),4)
        self.assertEqual(halfplanes([HalfPlane(h.a*3,h.b*3,h.c*3)for h in hs]),r)
    def test_26_point_segment_line_ray(self):
        line=[HalfPlane(1,0,0),HalfPlane(-1,0,0)]
        self.assertEqual(halfplanes(line).kind,'unbounded')
        ray=halfplanes(line+[HalfPlane(0,-1,0)])
        self.assertEqual((ray.kind,ray.vertices),('unbounded',(Point(0,0),)))
        segment=halfplanes(line+[HalfPlane(0,-1,0),HalfPlane(0,1,-2)])
        self.assertEqual((segment.kind,segment.vertices),('bounded',(Point(0,0),Point(0,2))))
        self.assertEqual(halfplanes(line+[HalfPlane(0,1,0),HalfPlane(0,-1,0)]).vertices,(Point(0,0),))
    def test_27_rational_triangle_and_witness(self):
        hs=[HalfPlane(-1,0,0),HalfPlane(0,-1,0),HalfPlane(2,3,-1)]
        r=halfplanes(hs);self.assertEqual(r.kind,'bounded')
        self.assertIn(Point(F(1,2),0),r.vertices);self.assertIn(Point(0,F(1,3)),r.vertices)
        self.assertTrue(all(h.contains(r.witness)for h in hs))
    def test_28_recession_certificates_constraint_subsets(self):
        hs=[HalfPlane(a,b,c)for a,b,c in [(1,0,-1),(-1,0,-1),(0,1,-1),(0,-1,-1),(1,1,-1),(-1,-1,-1)]]
        for part in subsets(hs):
            r=halfplanes(part);self.assertNotEqual(r.kind,'empty')
            self.assertTrue(all(h.contains(r.witness)for h in part))
            if r.kind=='unbounded':
                self.assertNotEqual(r.recession,Point(0,0))
                self.assertTrue(all(h.contains(r.witness+r.recession.scale(10**20))for h in part))
    def test_29_circle_all_grid_subsets_certificate(self):
        for p in subsets(GRID):
            c=enclosing_circle(p);self.assertTrue(circle_certificate(p,c))
    def test_30_circle_collinear_and_obtuse(self):
        c=enclosing_circle([Point(0,0),Point(4,0),Point(1,1)])
        self.assertEqual(c,diameter_circle(Point(0,0),Point(4,0)))
        self.assertIsNone(circumcircle(Point(0,0),Point(1,1),Point(2,2)))
    def test_31_circle_acute_and_reject_oversize(self):
        p=[Point(0,0),Point(4,0),Point(2,3)]
        c=enclosing_circle(p);self.assertEqual(c.center,Point(2,F(5,6)))
        self.assertEqual(c.radius2,F(169,36))
        self.assertFalse(circle_certificate(p,Circle(c.center,c.radius2+1)))
    def test_32_rational_and_large_scale_invariance(self):
        p=[Point(0,0),Point(2,0),Point(1,2)]
        c=enclosing_circle(p);n=F(10**30,7);shift=Point(17,-29)
        d=enclosing_circle([q.scale(n)+shift for q in p])
        self.assertEqual(d.center,c.center.scale(n)+shift)
        self.assertEqual(d.radius2,c.radius2*n*n)

    def test_33_welzl_against_exhaustive_supports(self):
        for p in subsets(GRID):
            expected=enclosing_circle(p)
            for seed in range(3):
                actual=welzl_circle(p,seed)
                self.assertEqual(actual,expected)
                self.assertTrue(circle_certificate(p,actual))
    def test_34_welzl_explicit_stack_and_local_random(self):
        import random
        state=random.getstate()
        p=[Point(i,0)for i in range(1500)]
        c=welzl_circle(p,19)
        self.assertEqual(c,diameter_circle(p[0],p[-1]))
        self.assertEqual(random.getstate(),state)
        self.assertEqual(welzl_circle(p[::-1]+p,19),c)

if __name__=='__main__':unittest.main()
