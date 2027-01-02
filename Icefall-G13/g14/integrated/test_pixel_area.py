"""Analytic controls, independent of any island or comparison table."""
import unittest
import numpy as np
from pixel_area import integrate,proximity
from pixel_oracle import one
from pixel_sites import residuals

def split(x):
    xy=np.array([[-1.,-1.],[x,-1.],[3.,-1.],[-1.,3.],[x,3.],[3.,3.]])
    tri=np.array([[0,1,4],[0,4,3],[1,2,5],[1,5,4]])
    return xy,tri

class Tests(unittest.TestCase):
    def test_affine(self):
        xy,tri=split(.1321)
        z=1+3*xy[:,0]-2*xy[:,1]
        a,b,err=integrate(xy,tri,z,np.ones(6),0.,0.,2)
        np.testing.assert_allclose(a,[[1.5,4.5],[-.5,2.5]],rtol=0,atol=1.e-12)
        np.testing.assert_allclose(b,1.)
        self.assertLess(err,1.e-12)

    def test_creases(self):
        for x in (0.,.01,.437,.5,.999,1.,1.5):
            xy,tri=split(x)
            f=np.maximum(x-xy[:,0],0.)
            z=abs(x-xy[:,0])
            for t in (tri,tri[::-1,::-1].copy()):
                a,b,_=integrate(xy,t,z,f,0.,0.,2)
                for i in [0,1]:
                    c=x-i
                    q=.5*(max(c,0.)**2-max(c-1.,0.)**2)
                    np.testing.assert_allclose(b[:,i],q,rtol=0,atol=2.e-13)
                    np.testing.assert_allclose(a[:,i],.5-c+2*q,rtol=0,atol=2.e-13)
                    alt=sum(one(xy[r]-[i,0],np.c_[z[r],f[r]]) for r in t)
                    np.testing.assert_allclose(alt,[1.,.5-c+2*q,q],rtol=0,atol=2.e-12)

    def test_missing(self):
        xy,t=split(.7)
        with self.assertRaises(ArithmeticError):integrate(xy,t[1:],xy[:,0],xy[:,1],0.,0.,2)

    def test_duplicate(self):
        xy,t=split(.7)
        with self.assertRaises(ArithmeticError):integrate(xy,np.vstack([t,t]),xy[:,0],xy[:,1],0.,0.,2)

    def test_distances(self):
        xy=np.array([[0.,0.],[10.,0.],[0.,10.]])
        d=proximity(xy,np.array([[0,1,2]]),np.zeros((5,5),int),0.,0.)
        self.assertAlmostEqual(d[4,4],1/np.sqrt(2))
        self.assertAlmostEqual(d[1,2],1.5)
        self.assertAlmostEqual(d[0,1],.5)

    def test_cancel(self):
        y,x=np.indices((128,128),dtype=float)
        z=20.+.25*x
        v=residuals(z,5.+np.sin(x),np.abs(y-64))
        for s in ('2','10'):
            g=v[s]['groups']['8-20']
            self.assertAlmostEqual(g['cancel'],1.)
            self.assertGreater(g['p75_m'][1],.1)
            self.assertLess(g['p75_m'][0],1.e-12)

    def test_bare(self):
        y,x=np.indices((128,128),dtype=float)
        v=residuals(.25*x+.08*np.sin(x),0.*x,x)
        for s in ('2','10'):
            g=v[s]['groups']['8-20']
            self.assertEqual(g['cancel'],0.)
            self.assertTrue(g['p75_m'][1]>0 and g['p75_m'][2]==0.)

if __name__=='__main__':unittest.main()
