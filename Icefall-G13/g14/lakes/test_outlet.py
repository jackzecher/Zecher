import math, unittest
import numpy as np
from scipy.optimize import brentq
from outlet import section,coefficient,head,balance,DAY,G
from daily import spill

class Outlet(unittest.TestCase):
    def test_rays(self):
        # Directed east. Interpolate both wings midway between vertices.
        x=np.array([[0.,0.],[2.,0.],[2.,2.],[-2.,2.],[-1.,-4.],[1.,-4.]])
        t=[[0,1,2],[0,2,3],[0,3,4],[0,4,5],[0,5,1]]
        z=np.array([0.,-1.,.4,1.6,1.,3.])
        for r in [0.,1.,2.]:
            c,s=np.cos(r),np.sin(r)
            xy=x@np.array([[c,s],[-s,c]])+312.
            np.testing.assert_allclose(section(xy,z+300,t,0,1),[2.,2.,1.])
        self.assertIsNone(section(x,z,t[:3],0,1))
        self.assertIsNone(section(x,-z,t,0,1))
        self.assertIsNone(section(x,z,t,0,0))

    def test_critical(self):
        for m in [1.,5.,10.]:
            for h in [.05,1.,10.]:
                q=coefficient(.3*m,.7*m)*h**2.5
                y=.8*h
                v=q/(.5*m*y**2)
                self.assertAlmostEqual(h,y+v*v/(2*G))
                self.assertAlmostEqual(v*v,G*y/2)

    def test_law(self):
        rng=np.random.default_rng(274)
        for p in (1.5,2.5):
            for e,a,b in 10.**rng.uniform([-5.,0.,-3.],[8.,6.,4.],(220,3)):
                y,q=head(e,a,b,p,DAY)
                ref=brentq(lambda t:a*t+DAY*b*t**p-e,0.,e/a,xtol=1.e-27)
                np.testing.assert_allclose(y,ref,rtol=1.e-10,atol=1.e-23)
                np.testing.assert_allclose(q+y*a,e,rtol=1.e-13)
                np.testing.assert_allclose(q,DAY*b*y**p,rtol=1.e-12)
                if p==1.5:np.testing.assert_allclose(q,spill(e,a,b/1.6,DAY),rtol=1e-8,atol=1e-10)
        self.assertEqual(head(-1.,5.,1.,2.5,DAY),(0.,0.))

    def test_branches(self):
        x=np.array([[32.,13.,0.],[0.,0.,2.]])
        for steps in (1,4):
            for free in [True,False]:
                q,stock,evap,h=balance(np.arange(3),np.array([2,2,-1]),x,np.array([1.,0.]),
                    np.array([1.,1.,1.]),np.array([0.,3.,4.]),np.array([0.,1.,1.]),
                    np.array([0.,-1.,3.]),np.full(3,2.5),steps,free)
                self.assertAlmostEqual(q[0,1],12. if free else 0.)
                self.assertEqual(q[0,0],32.)
                self.assertTrue(np.all(stock>=0))
                np.testing.assert_allclose(x.sum(1),q[:,2]+evap.sum(1)+np.diff(stock.sum(1)))
                self.assertTrue(np.all(h[:,2]>0))

if __name__=='__main__':unittest.main()
