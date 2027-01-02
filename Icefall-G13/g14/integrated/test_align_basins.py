import unittest
import numpy as np
from types import SimpleNamespace
from align_basins import rotate,profile,pair,score,raster,basin

class Shapes(unittest.TestCase):
    def setUp(self):
        self.xy=np.array([[0.,0.],[-1.,2.],[3.,4.],[.5,2.]])
        self.area=np.array([1.,2.,4.,9.])
        self.tri=np.array([[0,1,3],[0,2,3],[1,2,3]])
    def shape(self,p,a):
        land=np.ones(len(a),bool)
        coords=rotate(p,a,land,0)
        return raster(coords,self.tri,land,64)
    def test_align(self):
        r=.793
        mat=np.array([[np.cos(r),np.sin(r)],[-np.sin(r),np.cos(r)]])
        m=self.shape(self.xy,self.area)
        q=self.shape((self.xy@mat)*10-190,self.area*100)
        self.assertEqual(m,q)
        self.assertAlmostEqual(len(m)*16/4096,5,delta=.035)
        self.assertEqual(score(m,q),1.)
    def test_reflect(self):
        m=self.shape(self.xy,self.area)
        n=self.shape(self.xy*[-1,1],self.area)
        self.assertLess(score(m,n),.95)
        self.assertEqual(score(m,{(-i-1,j) for i,j in n}),1.)
    def test_trib(self):
        m=self.shape(self.xy,self.area)
        a=self.xy.copy()
        a[1,1]+=1.5
        self.assertLess(score(m,self.shape(a,self.area)),.8)
    def test_profile(self):
        xy=self.xy[:3]
        z=np.array([5.,29.,15.])
        p=profile(xy,z)
        q=profile(10*xy-152,32+z*5)
        np.testing.assert_allclose(p,q,atol=1.e-13)
        a=dict(seed=1,profile=p),{}
        b=dict(seed=2,profile=profile(xy,np.array([5.,7.,15.]))),{}
        self.assertGreater(pair(a,b)['detrended'],.3)
        self.assertIsNone(pair(a,b)['overlap']['64'])
        self.assertIsNone(profile(xy,np.ones(3)))
    def test_donors(self):
        b=SimpleNamespace(l_rec=np.array([0,0,1,1,0]),l_ord=np.arange(5),
                          area=np.ones(5),l_ocean=np.array([1,0,0,0,0]))
        size,m,p=basin(b)
        self.assertEqual(size,3.)
        self.assertEqual(m.tolist(),[False,True,True,True,False])
        self.assertEqual(p.tolist(),[1,2])
        b.l_ord[2:4]=[3,2]
        self.assertEqual(basin(b)[2].tolist(),[1,2])
        b.l_ord[1:3]=[3,1]
        with self.assertRaises(AssertionError):basin(b)
    def test_partial(self):
        xy=np.array([[0.,0.],[1.,0.],[0.,1.]])
        pts=raster(xy,np.array([[0,1,2]]),np.array([True,False,False]),8)
        self.assertEqual(pts,{(x,y) for x in range(4) for y in range(4) if x+y<=3})
        self.assertIsNone(score(pts,set()))
if __name__=='__main__':unittest.main()
