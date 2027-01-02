"""Direct component labels in all exact crossing intervals of small moving networks."""
import unittest

import numpy as np
from scipy import ndimage as ndi

from gate import compiled, solve


class Barrier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = compiled()
        cls.lib = cls.c.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None,None,None)

    def reference(self,x,y,sources,diagonal):
        cuts=x*y<0
        dates=np.unique(np.r_[0.,1.,x[cuts]/(x[cuts]-y[cuts])])
        t=.5*(dates[:-1]+dates[1:])
        dt=np.diff(dates)
        h,m,n,flags,_=solve(self.lib,x,y,diagonal,sources,t)
        obs=[]
        for time in t:
            mask=x*(1-time)+time*y>0.
            obs.append(ndi.binary_propagation(sources & mask,mask=mask,
                       structure=ndi.generate_binary_structure(2,1+int(diagonal))))
        active=np.asarray(obs)
        np.testing.assert_array_equal(active,flags)
        np.testing.assert_allclose(h,np.einsum('k,kij->ij',dt,active),rtol=0,atol=1e-12)
        np.testing.assert_allclose(m,np.einsum('k,kij->ij',dt*t,active),rtol=0,atol=1e-12)
        expected=np.count_nonzero(active[1:] & ~active[:-1],axis=0)+active[0]
        np.testing.assert_array_equal(n,expected)
        return h,m,n

    def test_never_open_together(self):
        x=np.array([[1.,1.,-2.,1.]])
        y=np.array([[1.,-2.,1.,1.]])
        src=np.array([[1,0,0,0]],bool)
        h,_,_=self.reference(x,y,src,False)
        self.assertEqual(h[0,-1],0.)
        self.assertTrue(np.maximum(x,y).min()>0)

    def test_two_windows_and_direction(self):
        x=np.array([[1.,1.,1.],[1.,-2.,1.],[1.,-2.,1.]])
        y=np.array([[1.,-2.,1.],[1.,-2.,1.],[1.,1.,1.]])
        src=np.zeros_like(x,dtype=bool)
        src[1,0]=True
        h,m,n=self.reference(x,y,src,False)
        self.assertEqual(n[1,2],2)
        self.assertAlmostEqual(h[1,2],2./3)
        self.assertAlmostEqual(m[1,2],1./3)
        u,v,_=self.reference(y,x,src,False)
        np.testing.assert_allclose(u,h)
        np.testing.assert_allclose(v,h-m)

    def test_isolated_and_diagonal(self):
        x=y=np.array([[1.,0.],[0.,1.]])
        src=np.array([[1,0],[0,0]],bool)
        for d in (True,False):
            h,_,_=self.reference(x,y,src,d)
            self.assertEqual(h[1,1],float(d))

    def test_many_networks(self):
        r=np.random.default_rng(20270101)
        for _ in range(100):
            x,y=r.uniform(-2,2,(2,5,8))
            sources=r.random(x.shape)<.12
            for d in (True,False):
                self.reference(x,y,sources,d)

    def test_bad_data(self):
        a=np.zeros((2,3))
        with self.assertRaises(ValueError):
            solve(self.lib,a,a.T)
        with self.assertRaises(ArithmeticError):
            solve(self.lib,a,a+np.nan)


if __name__=='__main__':
    unittest.main()
