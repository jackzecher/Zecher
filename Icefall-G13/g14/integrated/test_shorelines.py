import unittest
import numpy as np
from shorelines import loops,segments,outline,beam,star,profiles

def patch(xs,ys):
    xy=np.stack(np.meshgrid(xs,ys),axis=2).reshape((-1,2)).astype(float)
    idx=np.arange(len(xy)).reshape(len(ys),len(xs))
    a=idx[:-1,:-1].ravel()
    c=idx[1:,:-1].ravel()
    tr=np.vstack((np.stack([a,a+1,c+1],1),np.stack([c+1,c,a],1))).astype(np.int32)
    return xy,tr

class Check(unittest.TestCase):
    def test_square(self):
        land=np.zeros((25,25),bool)
        land[2:23,2:23]=True
        o=outline(land,60.)
        self.assertEqual(o['half_loss'],0.)
        self.assertEqual(o['reflected_loss'],0.)
        land[2,2]=False
        self.assertGreater(outline(land,60.)['half_loss'],0.)
    def test_loops(self):
        xy,tr=patch(np.arange(7),np.arange(5))
        z=-np.ones(len(xy))
        z[[16,18]]=1.
        m=z<0.
        vs=loops(xy,tr,z,m,z)[0]
        self.assertEqual(len(vs),2)
        self.assertAlmostEqual(vs[0][0],.75)
        n=np.where((tr==16).any(axis=1))[0][0]
        with self.assertRaises(ValueError):loops(xy,np.delete(tr,n,axis=0),z,m,z)
        a=loops(xy,tr[:,::-1],z,m,z)[1]
        self.assertAlmostEqual(a['signed_km2']*1.e6,1.5)
    def test_wrap(self):
        self.assertEqual(segments(np.array([1,0,0,1,1],bool),np.ones(5,bool)),[(3,3,3)])
        self.assertEqual(segments(np.ones(5,bool),np.zeros(5,bool)),[(0,5,0)])
        self.assertEqual(segments(np.zeros(5,bool),np.ones(5,bool)),[])
    def test_profiles(self):
        # The ray starts in the lower triangle, then traverses multiple cells.
        xy,tr=patch([-2000.,-100.,40.,80.,120.,2000.],[-500.,500.])
        z=xy[:,0]*1.5
        start=1
        d=np.array([50.,100.,250.,1000.])
        ptr,faces=star(len(xy),tr)
        def look(z,dx=1.,dy=0.):
            v=np.full(4,np.nan)
            a=beam(0.,13.,dx,dy,start,1.,xy,tr,z,ptr,faces,d,v)
            return a,v
        a,v=look(z)
        self.assertAlmostEqual(a[1],150.)
        self.assertTrue(a[2])
        np.testing.assert_allclose(v,d*1.5)
        a,v=look(-z,-1.)
        np.testing.assert_allclose(v,d*1.5)
        z[xy[:,0]==80.]=-60.
        a,v=look(z)
        self.assertAlmostEqual(a[0],60.)
        self.assertAlmostEqual(v[0],30.)
        self.assertTrue(np.isnan(v[1:]).all())
        a,v=look(xy[:,0],0.,1.)
        self.assertFalse(a[2])
        self.assertEqual(a[0],0.)

if __name__=='__main__':unittest.main()
