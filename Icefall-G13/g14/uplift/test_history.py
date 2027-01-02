import unittest
import numpy as np
from math import exp
from scipy.integrate import quad
from history import area,baseline,ramp

class TestHistory(unittest.TestCase):
    def test_constant(self):
        q=dict(t0=-6e6,t1=0.,wane=1.e6)
        self.assertEqual(area(q,-8e6,-7e6),0.)
        self.assertEqual(area(q,-6e6,-5.8e6),1.e5)
        self.assertEqual(area(q,-5.8e6,-3.8e6),2.e6)
        self.assertNotEqual(area(q,-5.95e6,-5.6e6),baseline(q,-5.95e6,-5.6e6))
    def test_invalid(self):
        q=dict(t0=-6e6,t1=0.,wane=1.e6)
        with self.assertRaises(ValueError):area(q,0.,-12.)
        with self.assertRaises(ValueError):area({**q,'wane':-1},-1.,0.)
    def test_numeric(self):
        rng=np.random.default_rng(814191)
        for w in (1.36e6,2e6,9e9,1e14):
            for a,b in [(-11e6,9e6),(-820000.,-710000.),(-3.1e6,-1.6e6),(-2.3e6,-2.05e6)]:
                q=dict(t0=a,t1=b,wane=w)
                pts=np.linspace(a-1.e5,min(0.,b+2.e5),205)
                # Refine numerical integration at slope changes, including a
                # possible triangular event, without using the analytic weights.
                k=[a,b,a+2.e5,b-3.e5,-2.2e6,(3*a+2*b)/5.]
                n=quad(lambda t:ramp(q,t)*exp(-max(0.,t+2.2e6)/w),
                       pts[0],pts[-1],points=k,epsabs=1.e-7,epsrel=1.e-12)[0]
                y=area(q,pts[0],pts[-1])
                self.assertAlmostEqual(n,y,delta=2.e-8)
                jitter=np.sort(rng.uniform(pts[0],pts[-1],250))
                sample=[pts[0],*jitter,pts[-1]]
                z=sum(area(q,c,d) for c,d in zip(sample,sample[1:]))
                self.assertAlmostEqual(z,y,delta=2.e-8)

if __name__=='__main__':unittest.main()

