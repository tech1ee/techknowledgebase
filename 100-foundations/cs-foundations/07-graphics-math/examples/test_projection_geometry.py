import math,unittest
from projection_geometry import *
from matrix_geometry import multiply
from homogeneous_geometry import unproject,viewport
class ProjectionTests(unittest.TestCase):
    def close(self,a,b):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=11)
    def test_zero_one_standard_endpoints(self):
        p=perspective(math.pi/3,16/9,.1,100);self.assertAlmostEqual(ndc(p,(0,0,-.1))[2],0);self.assertAlmostEqual(ndc(p,(0,0,-100))[2],1)
    def test_zero_one_reverse_endpoints(self):
        p=perspective(math.pi/3,16/9,.1,100,reverse=True);self.assertAlmostEqual(ndc(p,(0,0,-.1))[2],1);self.assertAlmostEqual(ndc(p,(0,0,-100))[2],0)
    def test_negative_one_standard_endpoints(self):
        p=perspective(math.pi/3,1,1,10,'negative_one_to_one');self.assertAlmostEqual(ndc(p,(0,0,-1))[2],-1);self.assertAlmostEqual(ndc(p,(0,0,-10))[2],1)
    def test_negative_one_reverse_endpoints(self):
        p=perspective(math.pi/3,1,1,10,'negative_one_to_one',True);self.assertAlmostEqual(ndc(p,(0,0,-1))[2],1);self.assertAlmostEqual(ndc(p,(0,0,-10))[2],-1)
    def test_infinite_standard_coefficients(self):self.assertEqual(depth_coefficients(.1,None),(-1,-.1))
    def test_infinite_reverse_coefficients(self):self.assertEqual(depth_coefficients(.1,None,reverse=True),(0,.1))
    def test_infinite_negative_one_coefficients(self):self.assertEqual(depth_coefficients(.1,None,'negative_one_to_one'),(-1,-.2))
    def test_negative_view_z_becomes_positive_w(self):self.assertEqual(apply(perspective(1,1,1,10),(0,0,-3,1))[3],3)
    def test_reference_coefficients(self):
        p=perspective(math.pi/3,16/9,.1,100);self.assertAlmostEqual(p[0][0],math.sqrt(3)*9/16);self.assertAlmostEqual(p[2][2],-100/99.9);self.assertAlmostEqual(p[2][3],-10/99.9)
    def test_fov_near_top_boundary(self):
        near=.5;fov=.8;p=perspective(fov,1.4,near,10);self.assertAlmostEqual(ndc(p,(0,near*math.tan(fov/2),-near))[1],1)
    def test_horizontal_fov_relation(self):
        fovy=.8;aspect=1.6;fovx=2*math.atan(aspect*math.tan(fovy/2));p=perspective(fovy,aspect,1,10);self.assertAlmostEqual(ndc(p,(math.tan(fovx/2),0,-1))[0],1)
    def test_perspective_extent_halves_with_distance(self):
        p=perspective(1,1,.1,100);self.assertAlmostEqual(ndc(p,(1,0,-10))[0],ndc(p,(1,0,-5))[0]/2)
    def test_orthographic_extent_independent_of_depth(self):
        p=orthographic(-2,2,-1,1,.1,100);self.assertEqual(ndc(p,(1,0,-5))[0],ndc(p,(1,0,-10))[0])
    def test_orthographic_zero_one_endpoints(self):
        p=orthographic(-2,2,-1,1,1,10);self.close(ndc(p,(-2,-1,-1)),(-1,-1,0));self.close(ndc(p,(2,1,-10)),(1,1,1))
    def test_orthographic_negative_one_endpoints(self):
        p=orthographic(-2,2,-1,1,1,10,'negative_one_to_one');self.close(ndc(p,(-2,-1,-1)),(-1,-1,-1));self.close(ndc(p,(2,1,-10)),(1,1,1))
    def test_orthographic_reverse_endpoints(self):
        p=orthographic(-2,2,-1,1,1,10,reverse=True);self.assertEqual(ndc(p,(0,0,-1))[2],1);self.assertEqual(ndc(p,(0,0,-10))[2],0)
    def test_off_axis_boundaries(self):
        p=frustum(-1,3,-2,2,1,10);self.close(ndc(p,(-1,-2,-1)),(-1,-1,0));self.close(ndc(p,(3,2,-1)),(1,1,0))
    def test_off_center_principal_point(self):
        width,height,fx,fy,cx,cy=100,100,50,50,25,75;n=1
        p=frustum(-cx*n/fx,(width-cx)*n/fx,(cy-height)*n/fy,cy*n/fy,n,10)
        self.close(viewport(ndc(p,(0,0,-2)),width,height,depth='zero_to_one')[:2],(cx,cy))
    def test_clip_depth_conversion(self):
        gl=perspective(1,1,1,10,'negative_one_to_one');vk=perspective(1,1,1,10);conversion=((1,0,0,0),(0,1,0,0),(0,0,.5,.5),(0,0,0,1));a=multiply(conversion,gl)
        for row1,row2 in zip(a,vk):self.close(row1,row2)
    def test_inverse_roundtrip(self):
        p=perspective(1,1,.1,100);point=(.3,.2,-5);self.close(unproject(ndc(p,point),p),point)
    def test_depth_distance_reconstruction(self):
        a,b=depth_coefficients(.1,100)
        for d in [.1,1,10,100]:self.assertAlmostEqual(distance_from_ndc(-a+b/d,a,b),d,places=10)
    def test_ideal_infinite_far_distance(self):self.assertEqual(distance_from_ndc(0,0,.1),math.inf)
    def test_binary32_rounding_observable(self):self.assertNotEqual(binary32(.1),.1)
    def test_reverse_scalar_storage_error_selected_distance(self):self.assertLess(storage_error(10000,reverse=True)['relative_error'],storage_error(10000)['relative_error'])
    def test_standard_infinite_storage_can_saturate(self):self.assertEqual(storage_error(1e8)['reconstructed'],math.inf)
    def test_reverse_storage_far_distance_finite(self):self.assertTrue(math.isfinite(storage_error(1e8,reverse=True)['reconstructed']))
    def test_huge_far_coefficients_avoid_near_far_product(self):
        a,b=depth_coefficients(1e200,1e300);self.assertTrue(math.isfinite(a)and math.isfinite(b))
    def test_near_zero_refused(self):
        with self.assertRaises(ValueError):perspective(1,1,0,10)
    def test_reversed_near_far_refused(self):
        with self.assertRaises(ValueError):perspective(1,1,10,1)
    def test_fov_extremes_refused(self):
        for fov in [0,math.pi]:
            with self.assertRaises(ValueError):perspective(fov,1,1,10)
    def test_aspect_zero_refused(self):
        with self.assertRaises(ValueError):perspective(1,0,1,10)
    def test_nonfinite_far_refused_use_explicit_limit(self):
        with self.assertRaises(ValueError):perspective(1,1,1,math.inf)
    def test_orthographic_collapsed_extent_refused(self):
        with self.assertRaises(ValueError):orthographic(1,1,-1,1,1,10)
    def test_unknown_depth_refused(self):
        with self.assertRaises(ValueError):perspective(1,1,1,10,'guess')
    def test_orthographic_negative_near_valid_parallel_volume(self):
        p=orthographic(-1,1,-1,1,-1,1);self.assertEqual(ndc(p,(0,0,1))[2],0)
if __name__=='__main__':unittest.main()
