import unittest,math
from homogeneous_geometry import *
from matrix_geometry import translation,scale,multiply,transpose

# RH, negative-Z camera, vertical90deg/aspect16:9/near1/far100, GL depth.
P=((9/16,0,0,0),(0,1,0,0),(0,0,-101/99,-200/99),(0,0,-1,0))
class HomogeneousTests(unittest.TestCase):
    def close(self,a,b):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=12)
    def test_positive_projective_scale(self):self.assertEqual(cartesian((2,4,6,2)),cartesian((1,2,3,1)))
    def test_negative_projective_scale(self):self.assertEqual(cartesian((-2,-4,-6,-2)),(1,2,3))
    def test_negative_scale_changes_clip_acceptance(self):
        self.assertTrue(inside((.2,.3,.4,1)));self.assertFalse(inside((-.2,-.3,-.4,-1)))
    def test_zero_not_projective_point(self):
        with self.assertRaises(ValueError):homogeneous((0,0,0,0))
    def test_ideal_no_finite_coordinate(self):
        with self.assertRaises(ValueError):cartesian((1,0,0,0))
    def test_tiny_w_overflow_refused(self):
        with self.assertRaises(ValueError):cartesian((1e308,0,0,1e-308))
    def test_affine_point_translation(self):self.close(cartesian(apply(translation(2,3,4),(1,2,3,1))),(3,5,7))
    def test_affine_direction_unchanged_by_translation(self):self.assertEqual(apply(translation(2,3,4),(1,2,3,0)),(1,2,3,0))
    def test_projective_direction_can_become_finite(self):self.close(cartesian(apply(P,(1,0,-1,0))),(9/16,0,101/99))
    def test_point_difference_is_vector(self):self.assertEqual(tuple(a-b for a,b in zip((2,3,4,1),(1,1,1,1))),(1,2,3,0))
    def test_equal_weight_point_sum_represents_midpoint(self):self.close(cartesian((4,6,8,2)),(2,3,4))
    def test_clip_numeric_walkthrough(self):self.close(apply(P,(2,3,-10,1)),(9/8,3,90/11,10))
    def test_ndc_numeric_walkthrough(self):self.close(cartesian(apply(P,(2,3,-10,1))),(9/80,.3,9/11))
    def test_viewport_and_depth_walkthrough(self):self.close(viewport(cartesian(apply(P,(2,3,-10,1))),1920,1080),(1068,378,10/11))
    def test_top_and_bottom_origin_differ(self):
        self.close(viewport((0,.5,0),100,100,'top_left'),(50,25,.5));self.close(viewport((0,.5,0),100,100,'bottom_left'),(50,75,.5))
    def test_gl_negative_z_accepted(self):self.assertTrue(inside((0,0,-.5,1)))
    def test_vulkan_negative_z_rejected(self):self.assertFalse(inside((0,0,-.5,1),'zero_to_one'))
    def test_zero_one_depth_not_remapped(self):self.close(viewport((0,0,.3),100,100,depth='zero_to_one'),(50,50,.3))
    def test_all_six_boundaries_included(self):
        for v in [(1,0,0,1),(-1,0,0,1),(0,1,0,1),(0,-1,0,1),(0,0,1,1),(0,0,-1,1)]:self.assertTrue(inside(v))
    def test_near_far_clip_boundaries(self):
        self.close(cartesian(apply(P,(0,0,-1,1))),(0,0,-1));self.close(cartesian(apply(P,(0,0,-100,1))),(0,0,1))
        self.assertTrue(inside(apply(P,(0,0,-1.000000000001,1))));self.assertTrue(inside(apply(P,(0,0,-99.9999999999,1))))
    def test_behind_camera_ndc_can_look_inside(self):
        h=apply(P,(0,0,10,1));self.assertEqual(cartesian(h)[:2],(0,0));self.assertFalse(inside(h))
    def test_triangle_all_inside(self):
        tri=[(0,0,0,1),(.5,0,0,1),(0,.5,0,1)];self.assertEqual(clip_polygon(tri),tri)
    def test_triangle_one_outside_becomes_quad(self):
        result=clip_polygon([(0,0,0,1),(2,0,0,1),(0,.5,0,1)]);self.assertEqual(len(result),4);self.assertTrue(all(inside(h)for h in result));self.assertEqual(sum(h[0]==1 for h in result),2)
    def test_triangle_all_vertices_outside_can_cover_view(self):
        result=clip_polygon([(-3,-3,0,1),(3,-3,0,1),(0,3,0,1)]);self.assertGreaterEqual(len(result),4);self.assertTrue(all(inside(h)for h in result))
    def test_triangle_entirely_outside_same_plane(self):self.assertEqual(clip_polygon([(2,0,0,1),(3,0,0,1),(2,1,0,1)]),[])
    def test_eye_plane_crossing_clipped_before_divide(self):
        tri=[apply(P,v)for v in [(-.2,-.2,-2,1),(.2,-.2,-2,1),(0,.2,1,1)]];result=clip_polygon(tri);self.assertTrue(result);self.assertTrue(all(h[3]>0 for h in result));self.assertTrue(all(evaluate(p,h)>=-1e-12 for h in result for p in planes()))
    def test_perspective_line_midpoint(self):self.assertAlmostEqual(perspective_scalar((.5,.5),(1,4),(0,1)),.2)
    def test_equal_w_is_linear(self):self.assertAlmostEqual(perspective_scalar((.25,.75),(2,2),(0,1)),.75)
    def test_perspective_triangle(self):self.assertAlmostEqual(perspective_scalar((.25,.25,.5),(1,2,4),(0,1,0)),.25)
    def test_interpolation_constant_preserved(self):self.assertAlmostEqual(perspective_scalar((.2,.8),(1,8),(7,7)),7)
    def test_scaled_w_same_interpolation(self):self.assertAlmostEqual(perspective_scalar((.5,.5),(1e-300,4e-300),(0,1)),.2)
    def test_unproject_roundtrip(self):
        world=(2,3,-10,1);clip_from_world=multiply(P,translation(-1,0,0));self.close(unproject(cartesian(apply(clip_from_world,world)),clip_from_world),world[:3])
    def test_inverse_infinite_far_endpoint_is_ideal(self):
        inf=((1,0,0,0),(0,1,0,0),(0,0,-1,-2),(0,0,-1,0));h=apply(inverse(inf),(0,0,1,1));self.assertEqual(h[3],0)
        with self.assertRaises(ValueError):unproject((0,0,1),inf)
    def test_plane_inverse_transpose_preserves_incidence(self):
        point=(1,2,-3,1);plane=(1,1,1,0)
        for m in [multiply(translation(2,3,4),scale(2,1,3)),P]:
            mapped=apply(m,point);mapped_plane=apply(transpose(inverse(m)),plane)
            self.assertAlmostEqual(sum(a*b for a,b in zip(mapped,mapped_plane)),0,places=12)
    def test_invalid_interpolation_w(self):
        with self.assertRaises(ValueError):perspective_scalar((.5,.5),(1,0),(0,1))
    def test_invalid_barycentric_sum(self):
        with self.assertRaises(ValueError):perspective_scalar((.5,.8),(1,1),(0,1))
    def test_nonfinite_refused(self):
        with self.assertRaises(ValueError):cartesian((math.nan,0,0,1))
    def test_unknown_depth_refused(self):
        with self.assertRaises(ValueError):inside((0,0,0,1),'guess')
    def test_invalid_viewport_refused(self):
        with self.assertRaises(ValueError):viewport((0,0,0),0,100)
    def test_malformed_clip_polygon_refused(self):
        with self.assertRaises(ValueError):clip_polygon([(0,0,0,1)])
if __name__=='__main__':unittest.main()
