from fence import K,perimeter,segment,rating,root,integrate
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
import unittest

class Fence(unittest.TestCase):
    def test_edge_integral(self):
        rng=np.random.default_rng(31)
        for lo,hi,h in [(0.,0.,2.),(3.,5.,1.),(3.,5.,3.),(0.,3.,1.),
                        (0.,1.,1.),(0.,1.e-14,1.),(1.,1.000000000001,3.),
                        *[(0.,x,y) for x,y in 10**rng.uniform(-4,4,(150,2))]]:
            f,g=segment(h,lo,hi)
            z=0. if h<=lo else (1. if h>=hi else (h-lo)/(hi-lo))
            for val,m,p in [(f,1.,1.5),(g,1.5,.5)]:
                ref=quad(lambda t:m*max(0.,h-lo-t*(hi-lo))**p,0.,z,epsabs=1e-26)[0]
                np.testing.assert_allclose(val,ref,rtol=1.e-9,atol=1.e-15)

    def test_partition(self):
        xy=np.array([[0.,0.],[0.,1.],[1.,1.],[1.,0.],[.5,.5]])
        faces=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        z=np.array([0.,0.,0.,0.,-1.])
        w=perimeter(xy,z,faces,0,0.)
        self.assertEqual(w.shape,(4,4))
        self.assertEqual(rating(1.,w,0,4,False)[0],K*4.)
        self.assertEqual(rating(1.,w,0,4,True)[0],K*2.)
        np.testing.assert_array_equal(perimeter(2.*xy,z+1500.,faces,0,1500.)[:,2],2*w[:,2])
        self.assertRaises(ArithmeticError,perimeter,xy,z,faces,0,1.)
        self.assertRaises(ArithmeticError,perimeter,xy,z,np.vstack([faces,faces]),0,0.)

    def test_roots(self):
        seg=np.array([[0.,.1,23.,1.],[1.,5.,2.,0.],[.22,.22,4.,0.]])
        for assigned in [False,True]:
            for volume in np.geomspace(1e-8,1e9,60):
                for storage,dt in [(0.,1.),(222.,86400.)]:
                    h,q=root(volume,storage,dt,seg,0,3,assigned)
                    f=lambda t:rating(t,seg,0,3,assigned)[0]*dt+storage*t-volume
                    np.testing.assert_allclose(h,brentq(f,0.,1.e8,xtol=1e-27),rtol=1e-10)
                    np.testing.assert_allclose(h*storage+q*dt,volume,rtol=1.e-12)
                    self.assertGreaterEqual(h,0)
                    self.assertGreaterEqual(q,0)
        self.assertTrue(np.isinf(root(3.,0.,1.,seg,1,3,True)[0]))

    def test_route(self):
        for steps in [1,4]:
            s=np.array([[0.,1.,2.,1.],[0.,2.,4.,0.]])
            vol=np.array([[202.,0.],[13.,88.],[0.,0.],[0.,0.]])
            for assigned in [False,True]:
                q,a,e,h,r=integrate(np.arange(2),np.array([1,-1]),vol,np.full(4,.25),
                       np.full(2,.5),np.full(2,5.),np.full(2,2.),steps,s,np.arange(3),assigned)
                np.testing.assert_allclose(vol.sum(1),q[:,1]+e.sum(1)+np.diff(a.sum(1)),atol=1.e-11)
                self.assertTrue(np.all(a>=0) and np.all(q>=0))
                self.assertEqual(q[:,1].sum()==0,assigned)
                self.assertLess(r,1.e-8)

if __name__=='__main__':unittest.main()
