import math,unittest
from convention_walkthrough import translate,project_gl90,inside_gl_point,perspective_divide,window_xy,walkthrough
class GraphicsConventionTests(unittest.TestCase):
    def test_translation_moves_point(self):self.assertEqual(translate((1,2,3,1),(4,5,6)),(5,7,9,1))
    def test_translation_leaves_direction(self):self.assertEqual(translate((1,2,3,0),(4,5,6)),(1,2,3,0))
    def test_inverse_camera_translation(self):self.assertEqual(translate(translate((2,3,4,1),(1,2,3)),(-1,-2,-3)),(2,3,4,1))
    def test_named_spaces(self):
        w=walkthrough();self.assertEqual(w['world'],(2,1,-2,1));self.assertEqual(w['eye'],(1,1,-2,1))
    def test_homogeneous_clip_is_not_ndc(self):self.assertEqual(walkthrough()['clip'],(0.75,1,0.25,2))
    def test_perspective_divide(self):self.assertEqual(walkthrough()['ndc'],(0.375,0.5,0.125))
    def test_window_continuous_coordinates(self):self.assertEqual(walkthrough()['window_bottom_left'],(550,450))
    def test_near_depth_boundary(self):self.assertEqual(perspective_divide(project_gl90((0,0,-1,1)))[2],-1)
    def test_far_depth_boundary(self):self.assertEqual(perspective_divide(project_gl90((0,0,-9,1)))[2],1)
    def test_outside_x_rejected_as_point(self):self.assertFalse(inside_gl_point((3,0,0,2)))
    def test_point_behind_camera_rejected(self):self.assertFalse(inside_gl_point(project_gl90((0,0,2,1))))
    def test_zero_w_not_divided(self):
        with self.assertRaises(ValueError):perspective_divide((0,0,0,0))
    def test_zero_near_refused(self):
        with self.assertRaises(ValueError):project_gl90((0,0,-2,1),near=0)
    def test_reversed_planes_refused(self):
        with self.assertRaises(ValueError):project_gl90((0,0,-2,1),near=9,far=1)
    def test_zero_aspect_refused(self):
        with self.assertRaises(ValueError):project_gl90((0,0,-2,1),aspect=0)
    def test_nonfinite_projection_refused(self):
        with self.assertRaises(ValueError):project_gl90((math.inf,0,-2,1))
    def test_nonfinite_point_not_inside(self):self.assertFalse(inside_gl_point((math.nan,0,0,1)))
    def test_invalid_viewport_refused(self):
        with self.assertRaises(ValueError):window_xy((0,0,0),width=0)
    def test_finite_projection_inputs_can_overflow(self):
        with self.assertRaises(ValueError):project_gl90((1,1,-2,1),near=1e308,far=1.7e308)
    def test_division_overflow_refused(self):
        with self.assertRaises(ValueError):perspective_divide((1e308,0,0,1e-308))
    def test_infinite_viewport_refused(self):
        with self.assertRaises(ValueError):window_xy((0,0,0),width=math.inf)
    def test_nonuniform_scale_needs_normal_rule(self):
        tangent=(2,-1,0);wrong=(2,1,0);right=(0.5,1,0)
        dot=lambda a,b:sum(x*y for x,y in zip(a,b))
        self.assertEqual(dot(wrong,tangent),3);self.assertEqual(dot(right,tangent),0)
if __name__=='__main__':unittest.main()
