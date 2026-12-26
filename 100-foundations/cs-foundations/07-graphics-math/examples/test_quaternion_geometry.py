import unittest,math,struct,random
from quaternion_geometry import *
from matrix_geometry import apply,transpose,multiply
I=(1,0,0,0)
class QuaternionTests(unittest.TestCase):
    def close(self,a,b):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=12)
    def test_identity_rotation(self):self.close(rotate(I,(1,2,3)),(1,2,3))
    def test_z90_worked_example(self):self.close(rotate(axis_angle((0,0,1),math.pi/2),(1,0,0)),(0,1,0))
    def test_half_angle_components(self):self.close(axis_angle((0,0,1),math.pi/2),(math.sqrt(.5),0,0,math.sqrt(.5)))
    def test_axis_normalized_by_constructor(self):self.close(axis_angle((0,0,9),.7),axis_angle((0,0,1),.7))
    def test_zero_axis_refused(self):
        with self.assertRaises(ValueError):axis_angle((0,0,0),1)
    def test_zero_quaternion_refused(self):
        with self.assertRaises(ValueError):normalized((0,0,0,0))
    def test_nonfinite_refused(self):
        with self.assertRaises(ValueError):normalized((math.nan,0,0,1))
    def test_huge_normalization(self):self.close(normalized((1e308,1e308,0,0)),(math.sqrt(.5),math.sqrt(.5),0,0))
    def test_subnormal_normalization(self):self.close(normalized((1e-320,0,0,0)),I)
    def test_sign_same_orientation(self):
        q=axis_angle((1,2,3),.8);self.close(rotate(q,(1,0,0)),rotate(tuple(-x for x in q),(1,0,0)))
    def test_conjugate_undoes_unit_rotation(self):
        q=axis_angle((1,2,3),.8);self.close(rotate(conjugate(q),rotate(q,(1,2,3))),(1,2,3))
    def test_general_conjugate_not_inverse(self):self.close(product((2,0,0,0),conjugate((2,0,0,0))),(4,0,0,0))
    def test_normalizing_rotate_wrapper_handles_scale(self):
        q=axis_angle((0,1,0),.8);self.close(rotate(tuple(2*x for x in q),(1,2,3)),rotate(q,(1,2,3)))
    def test_composition_order(self):
        a=axis_angle((1,0,0),.7);b=axis_angle((0,1,0),1);self.close(rotate(product(b,a),(1,2,3)),rotate(b,rotate(a,(1,2,3))))
    def test_noncommutative(self):
        a=axis_angle((1,0,0),math.pi/2);b=axis_angle((0,1,0),math.pi/2);self.assertGreater(length(tuple(x-y for x,y in zip(rotate(product(a,b),(0,0,1)),rotate(product(b,a),(0,0,1))))),1)
    def test_rotation_preserves_length(self):self.assertAlmostEqual(length(rotate(axis_angle((1,2,3),.9),(1,4,7))),math.sqrt(66),places=12)
    def test_matrix_matches_sandwich(self):
        q=axis_angle((1,2,3),.9);self.close(apply(rotation_matrix(q),(1,2,3,0))[:3],rotate(q,(1,2,3)))
    def test_matrix_remains_orthogonal_at_euler_singularity(self):
        q=axis_angle((0,1,0),math.pi/2);r=rotation_matrix(q);m=multiply(transpose(r),r)
        for i in range(4):self.close(m[i],tuple(float(i==j)for j in range(4)))
    def test_euler_gimbal_redundant_parameters(self):
        def euler(yaw,pitch,roll):return product(axis_angle((0,0,1),yaw),product(axis_angle((0,1,0),pitch),axis_angle((1,0,0),roll)))
        self.close(rotate(euler(.4,math.pi/2,.1),(1,2,3)),rotate(euler(.7,math.pi/2,.4),(1,2,3)))
    def test_slerp_endpoints_orientation(self):
        q=axis_angle((0,0,1),2);self.assertAlmostEqual(angular_distance(slerp(I,q,0),I),0);self.assertAlmostEqual(angular_distance(slerp(I,q,1),q),0)
    def test_slerp_midpoint(self):self.close(rotate(slerp(I,axis_angle((0,0,1),math.pi/2),.5),(1,0,0)),(math.sqrt(.5),math.sqrt(.5),0))
    def test_slerp_linear_t_constant_angle_increments(self):
        q=axis_angle((0,0,1),2);samples=[slerp(I,q,t)for t in [0,.25,.5,.75,1]]
        for a,b in zip(samples,samples[1:]):self.assertAlmostEqual(angular_distance(a,b),.5,places=12)
    def test_slerp_antipodal_sign_no_zero(self):self.close(slerp(I,(-1,0,0,0),.5),I)
    def test_nlerp_shortest_sign_no_zero(self):self.close(nlerp(I,(-1,0,0,0),.5),I)
    def test_nlerp_same_arc_different_speed(self):
        q=axis_angle((0,0,1),2);self.assertGreater(abs(angular_distance(I,nlerp(I,q,.25))-.5),.01);self.assertAlmostEqual(angular_distance(I,nlerp(I,q,.5)),1,places=12)
    def test_slerp_close_fallback_finite(self):self.assertAlmostEqual(math.hypot(*slerp(I,axis_angle((1,0,0),1e-8),.3)),1,places=12)
    def test_interpolation_parameter_refused(self):
        with self.assertRaises(ValueError):slerp(I,I,2)
    def test_shortest_path_discards_full_turn(self):self.close(slerp(I,axis_angle((0,0,1),2*math.pi),.5),I)
    def test_from_to_antiparallel(self):self.close(rotate(from_to((1,0,0),(-1,0,0)),(1,0,0)),(-1,0,0))
    def test_from_to_general(self):self.close(rotate(from_to((1,0,0),(0,2,0)),(1,0,0)),(0,1,0))
    def test_world_and_body_angular_velocity_differ(self):
        q=axis_angle((0,0,1),math.pi/2);a=advance(q,(1,0,0),.5,'world');b=advance(q,(1,0,0),.5,'body');self.assertGreater(angular_distance(a,b),.1)
    def test_zero_angular_velocity(self):self.close(advance(I,(0,0,0),1),I)
    def test_constant_angular_velocity_step(self):self.close(rotate(advance(I,(0,0,math.pi),.5),(1,0,0)),(0,1,0))
    def test_compression_wire_length(self):self.assertEqual(len(encode_smallest_three(I)),7)
    def test_compression_error_bound_selected_inputs(self):
        rng=random.Random(17)
        for _ in range(100):
            q=normalized(tuple(rng.uniform(-1,1)for _ in range(4)));self.assertLess(angular_distance(q,decode_smallest_three(encode_smallest_three(q))),1e-4)
    def test_compression_sign_equivalence(self):
        q=axis_angle((1,2,3),.7);self.assertEqual(encode_smallest_three(q),encode_smallest_three(tuple(-x for x in q)))
    def test_invalid_compression_refused(self):
        with self.assertRaises(ValueError):decode_smallest_three(struct.pack('>B3h',4,0,0,0))
    def test_malformed_quaternion_refused(self):
        with self.assertRaises(ValueError):normalized((1,2,3))
if __name__=='__main__':unittest.main()
