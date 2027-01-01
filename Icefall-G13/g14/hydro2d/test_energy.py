import unittest
import numpy as np
from energy import G,critical,evolve

class TestEnergy(unittest.TestCase):
    def test_flat(self):
        for n in [1,2,35]:
            for q in [.01,.5,25.]:
                h,u,H=critical(np.full(n,1122.),.2,q)
                d=(q*q/(G*(.2*n)**2))**(1/3)
                np.testing.assert_allclose(h,d,rtol=1.e-12)
                self.assertAlmostEqual(u,np.sqrt(G*d))
                self.assertAlmostEqual(H,1122.+1.5*d)
    def test_compound(self):
        rng=np.random.default_rng(20270101)
        for _ in range(120):
            n=int(rng.integers(2,40))
            z=np.round(rng.exponential(.4,n),1)
            q=10**rng.uniform(-2,1.)
            h,u,H=critical(z,.1,q)
            self.assertAlmostEqual(.1*h.sum()*u,q)
            self.assertTrue(np.all(h>=0))
            s=z.min()+np.geomspace(.0001,12.,10000)
            a=np.maximum(0.,s[:,None]-z).sum(axis=1)*.1
            probe=s+(q/a)**2/(2*G)
            self.assertLessEqual(H,min(probe)+1.e-12)
            h2,u2,H2=critical(z[::-1]+2000.,.1,q)
            self.assertAlmostEqual(H2-2000.,H,places=9)
            self.assertAlmostEqual(u2,u,places=8)
            np.testing.assert_allclose(h2[::-1],h,atol=1.e-11)
    def test_cut(self):
        z=np.zeros((10,60));z[:,30:32]=.6
        q=.012; dx=.1
        h,u,H=critical(z[:,0],dx,q)
        src=np.c_[h,h*u,h*0.]
        a,r,_=evolve(z,np.zeros(z.shape+(3,)),dx,1.,(3,1,0,0),src,rough=.03)
        self.assertAlmostEqual(r['inflow'],q)
        a,t,_=evolve(z,a,dx,4.,(1,1,0,0),rough=.03)
        self.assertEqual(t['inflow'],0.)
        # The gravity wave initially moves away from the inlet. Test the
        # early budget as well as eventual release after the reflection.
        self.assertAlmostEqual(t['west']+t['after'],r['after'])
        self.assertEqual(t['east'],0.)
        r=t
        a,t,_=evolve(z,a,dx,60.,(1,1,0,0),rough=.03)
        self.assertEqual(t['inflow'],0.)
        self.assertGreater(t['west'],0.)
        self.assertEqual(t['east'],0.)
        self.assertAlmostEqual(t['west']+t['after'],r['after'])
    def test_errors(self):
        for z,d,q in [([],.2,1.),([1],0,1.),([1.],.2,0.),([np.nan],.2,.4)]:
            with self.assertRaises(ValueError):critical(z,d,q)
if __name__=='__main__':unittest.main()
