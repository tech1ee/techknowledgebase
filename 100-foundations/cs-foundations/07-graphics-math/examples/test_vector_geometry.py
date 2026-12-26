import math,unittest
from vector_geometry import *
class VectorGeometryTests(unittest.TestCase):
    def assertVec(self,a,b):
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=12)
    def test_displacement_subtraction(self):self.assertEqual(sub((4,6,3),(1,2,3)),(3,4,0))
    def test_add_displacements(self):self.assertEqual(add((1,0,0),(0,2,0)),(1,2,0))
    def test_pythagorean_length(self):self.assertEqual(length((3,4,0)),5)
    def test_three_components_required(self):
        with self.assertRaises(ValueError):unit((1,2))
    def test_zero_normalization_refused(self):
        with self.assertRaises(ValueError):unit((0,0,0))
    def test_nan_component_refused(self):
        with self.assertRaises(ValueError):unit((math.nan,0,0))
    def test_infinite_component_refused(self):
        with self.assertRaises(ValueError):unit((math.inf,0,0))
    def test_scaled_normalization_large(self):self.assertVec(unit((1e308,1e308,0)),(math.sqrt(.5),math.sqrt(.5),0))
    def test_normalization_when_length_unrepresentable(self):
        a=(1.7e308,1.7e308,0)
        with self.assertRaises(OverflowError):length(a)
        self.assertVec(unit(a),(math.sqrt(.5),math.sqrt(.5),0))
    def test_scaled_normalization_subnormal(self):self.assertEqual(unit((5e-324,0,0)),(1,0,0))
    def test_normalization_preserves_sign(self):self.assertEqual(unit((-3,0,0)),(-1,0,0))
    def test_dot_acute_does_not_mean_parallel(self):self.assertAlmostEqual(dot(unit((1,0,0)),unit((1,1,0))),math.sqrt(.5),places=15)
    def test_right_angle(self):self.assertAlmostEqual(angle((1,0,0),(0,1,0)),math.pi/2)
    def test_opposite_angle(self):self.assertEqual(angle((1,0,0),(-1,0,0)),math.pi)
    def test_zero_vector_has_no_angle(self):
        with self.assertRaises(ValueError):angle((0,0,0),(1,0,0))
    def test_very_small_angle(self):self.assertAlmostEqual(angle((1,0,0),(1,1e-12,0)),1e-12,places=24)
    def test_cross_basis_orientation(self):self.assertEqual(cross((1,0,0),(0,1,0)),(0,0,1))
    def test_cross_swap_reverses(self):self.assertEqual(cross((0,1,0),(1,0,0)),(0,0,-1))
    def test_cross_not_associative(self):
        a=(1,0,0);b=(0,1,0);c=(0,1,0)
        self.assertNotEqual(cross(cross(a,b),c),cross(a,cross(b,c)))
    def test_cross_perpendicular(self):
        a=(1,2,3);b=(4,-1,2);n=cross(a,b)
        self.assertEqual(dot(n,a),0);self.assertEqual(dot(n,b),0)
    def test_triangle_area(self):self.assertEqual(triangle_area((0,0,0),(2,0,0),(.5,1.5,0)),1.5)
    def test_triangle_winding_changes_normal(self):
        self.assertVec(triangle_normal((0,0,0),(2,0,0),(.5,1.5,0)),(0,0,1))
        self.assertVec(triangle_normal((0,0,0),(.5,1.5,0),(2,0,0)),(0,0,-1))
    def test_collinear_triangle_refused(self):
        with self.assertRaises(ValueError):triangle_normal((0,0,0),(1,0,0),(2,0,0))
    def test_repeated_triangle_vertex_refused(self):
        with self.assertRaises(ValueError):triangle_normal((0,0,0),(0,0,0),(1,0,0))
    def test_dimensionless_angular_degeneracy_policy(self):
        with self.assertRaises(ValueError):triangle_normal((0,0,0),(1,0,0),(1,1e-13,0),min_sine=1e-12)
        self.assertVec(triangle_normal((0,0,0),(1,0,0),(1,1e-13,0),min_sine=0),(0,0,1))
    def test_negative_projection_is_signed(self):self.assertEqual(project((-2,1,0),(1,0,0)),(-2,0,0))
    def test_projection_rejects_zero_axis(self):
        with self.assertRaises(ValueError):project((1,2,3),(0,0,0))
    def test_reflection_preserves_nonunit_incident_magnitude(self):self.assertEqual(reflect((1,-1,0),(0,1,0)),(1,1,0))
    def test_reflection_wrapper_normalizes_normal(self):self.assertEqual(reflect((1,-1,0),(0,2,0)),(1,1,0))
    def test_reflection_zero_normal_refused(self):
        with self.assertRaises(ValueError):reflect((1,-1,0),(0,0,0))
    def test_refraction_normal_incidence(self):self.assertVec(refract((0,-1,0),(0,1,0),2/3),(0,-1,0))
    def test_total_internal_reflection_is_no_transmitted_ray(self):self.assertIsNone(refract((math.sqrt(.75),-.5,0),(0,1,0),1.5))
    def test_invalid_refractive_ratio_refused(self):
        with self.assertRaises(ValueError):refract((0,-1,0),(0,1,0),0)
    def test_unnormalized_ray_changes_parameter_not_hit(self):
        t,p=ray_plane((0,2,0),(0,-2,0),(0,1,0),0)
        unit_t,unit_p=ray_plane((0,2,0),(0,-1,0),(0,1,0),0)
        self.assertEqual((t,unit_t),(1,2));self.assertEqual(p,unit_p)
    def test_plane_normal_and_offset_can_scale_together(self):
        self.assertEqual(ray_plane((0,5,0),(0,-2,0),(0,2,0),2),ray_plane((0,5,0),(0,-2,0),(0,1,0),1))
    def test_parallel_ray_has_no_single_hit(self):self.assertIsNone(ray_plane((0,2,0),(1,0,0),(0,1,0),0))
    def test_behind_origin_is_not_ray_hit(self):self.assertIsNone(ray_plane((0,2,0),(0,1,0),(0,1,0),0))
    def test_zero_ray_direction_refused(self):
        with self.assertRaises(ValueError):ray_plane((0,2,0),(0,0,0),(0,1,0),0)
    def test_interpolated_unit_normals_not_unit(self):self.assertAlmostEqual(length((.5,.5,0)),math.sqrt(.5))
    def test_frame_mismatch_refused(self):
        with self.assertRaises(ValueError):framed_dot(FramedVector('world',(1,0,0)),FramedVector('local',(1,0,0)))
    def test_matching_frame_dot(self):self.assertEqual(framed_dot(FramedVector('world',(1,0,0)),FramedVector('world',(1,0,0))),1)
    def test_overflow_is_not_silent(self):
        with self.assertRaises(OverflowError):dot((1e308,0,0),(1e308,0,0))
    def test_large_origin_can_lose_small_displacement(self):self.assertEqual(sub((1e20+1,0,0),(1e20,0,0)),(0,0,0))
if __name__=='__main__':unittest.main()
