import math,unittest
from matrix_geometry import *

class MatrixTests(unittest.TestCase):
    def close(self,a,b):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=12)
    def matrix_close(self,a,b):
        for x,y in zip(a,b):self.close(x,y)
    def test_identity_point(self):self.assertEqual(apply(identity(),(1,2,3,1)),(1,2,3,1))
    def test_identity_product(self):self.assertEqual(multiply(identity(),translation(1,2,3)),translation(1,2,3))
    def test_translation_point(self):self.assertEqual(apply(translation(2,3,4),(1,2,3,1)),(3,5,7,1))
    def test_translation_direction(self):self.assertEqual(apply(translation(2,3,4),(1,2,3,0)),(1,2,3,0))
    def test_rotation_y_orientation(self):self.close(apply(rotation_y(math.pi/2),(1,0,0,0)),(0,0,-1,0))
    def test_rotation_inverse_transpose(self):self.matrix_close(inverse(rotation_y(.7)),transpose(rotation_y(.7)))
    def test_translation_transpose_not_inverse(self):self.assertNotEqual(inverse(translation(1,2,3)),transpose(translation(1,2,3)))
    def test_noncommuting(self):self.assertNotEqual(multiply(translation(1,0,0),rotation_y(1)),multiply(rotation_y(1),translation(1,0,0)))
    def test_trs_walkthrough(self):
        m=multiply(translation(2,0,3),multiply(rotation_y(math.pi/4),scale(1.2,1.2,1.2)))
        self.close(apply(m,(.5,.8,0,1)),(2+.6/math.sqrt(2),.96,3-.6/math.sqrt(2),1))
    def test_world_vs_local_increment(self):
        r=rotation_y(math.pi/2);t=translation(1,0,0)
        self.close(apply(multiply(t,r),(0,0,0,1)),(1,0,0,1))
        self.close(apply(multiply(r,t),(0,0,0,1)),(0,0,-1,1))
    def test_pivot_kept_fixed(self):
        t=translation(2,0,3);m=multiply(t,multiply(rotation_y(1),translation(-2,0,-3)))
        self.close(apply(m,(2,0,3,1)),(2,0,3,1))
    def test_inverse_reverses_product(self):
        a=translation(2,0,3);b=rotation_y(.7)
        self.matrix_close(inverse(multiply(a,b)),multiply(inverse(b),inverse(a)))
    def test_inverse_requires_row_swap(self):self.matrix_close(multiply(inverse(rotation_y(math.pi/2)),rotation_y(math.pi/2)),identity())
    def test_singular_zero_scale(self):
        with self.assertRaises(ValueError):inverse(scale(1,0,1))
    def test_dependent_rows_singular(self):
        with self.assertRaises(ValueError):inverse(((1,2,0,0),(2,4,0,0),(0,0,1,0),(0,0,0,1)))
    def test_tiny_determinant_can_be_well_conditioned_linear_scale(self):
        self.matrix_close(multiply(scale(1e-100,1e-100,1e-100),inverse(scale(1e-100,1e-100,1e-100))),identity())
    def test_column_translation_indices(self):self.assertEqual(pack(translation(2,3,4))[12:15],(2,3,4))
    def test_row_translation_indices(self):
        a=pack(translation(2,3,4),'row');self.assertEqual((a[3],a[7],a[11]),(2,3,4))
    def test_pack_roundtrip(self):
        m=multiply(rotation_y(.3),translation(2,3,4))
        for order in ['row','column']:self.assertEqual(unpack(pack(m,order),order),m)
    def test_wrong_unpack_is_transpose(self):
        m=translation(2,3,4);self.assertEqual(unpack(pack(m,'row'),'column'),transpose(m))
    def test_row_vector_equivalence(self):
        m=multiply(translation(2,3,4),rotation_y(.7));v=(1,2,3,1);mt=transpose(m)
        self.close(tuple(sum(v[k]*mt[k][j] for k in range(4))for j in range(4)),apply(m,v))
    def test_normal_perpendicular_nonuniform(self):
        m=multiply(rotation_y(.7),scale(2,1,1));t=apply(m,(1,1,0,0));n=apply(normal_matrix(m),(1,-1,0,0))
        self.assertAlmostEqual(sum(t[i]*n[i]for i in range(3)),0,places=12)
    def test_naive_normal_fails(self):
        m=scale(2,1,1);t=apply(m,(1,1,0,0));n=apply(m,(1,-1,0,0));self.assertEqual(sum(t[i]*n[i]for i in range(3)),3)
    def test_normal_ignores_translation(self):self.assertEqual(normal_matrix(translation(7,8,9)),identity())
    def test_uniform_normal_matrix_not_equal_scale(self):self.assertNotEqual(normal_matrix(scale(2,2,2)),scale(2,2,2))
    def test_projective_not_affine_normal(self):
        with self.assertRaises(ValueError):normal_matrix(((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,-1,0)))
    def test_view_sends_eye_to_origin(self):self.close(apply(look_at((1,2,3),(1,2,2),(0,1,0)),(1,2,3,1)),(0,0,0,1))
    def test_inverse_view_recovers_eye(self):self.close(apply(inverse(look_at((1,2,3),(1,2,2),(0,1,0))),(0,0,0,1)),(1,2,3,1))
    def test_view_target_negative_z(self):self.close(apply(look_at((0,0,3),(0,0,0),(0,1,0)),(0,0,0,1)),(0,0,-3,1))
    def test_degenerate_look_at(self):
        with self.assertRaises(ValueError):look_at((0,0,0),(0,0,-1),(0,0,1))
    def test_zero_view_direction(self):
        with self.assertRaises(ValueError):look_at((0,0,0),(0,0,0),(0,1,0))
    def test_reflection_reverses_winding(self):
        m=scale(-1,1,1);u=apply(m,(1,0,0,0));v=apply(m,(0,1,0,0));self.assertEqual(cross(u[:3],v[:3]),(0,0,-1))
    def test_nonfinite_matrix_refused(self):
        with self.assertRaises(ValueError):scale(math.nan,1,1)
    def test_malformed_shape_refused(self):
        with self.assertRaises(ValueError):matrix(((1,2),))
    def test_malformed_value_refused(self):
        with self.assertRaises(ValueError):apply(identity(),(1,2,3))
    def test_overflow_refused(self):
        with self.assertRaises(ValueError):apply(scale(1e308,1,1),(2,0,0,1))
    def test_pack_order_refused(self):
        with self.assertRaises(ValueError):pack(identity(),'sideways')
    def test_unpack_length_refused(self):
        with self.assertRaises(ValueError):unpack([1,2,3])

if __name__=='__main__':unittest.main()
