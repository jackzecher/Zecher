"""C2 diagnostics independent of large-island output."""
import itertools
import unittest
import numpy as np
from scipy.optimize import root,brentq
from test_upwind import case
from finite import solve


class Checks(unittest.TestCase):
    def test_nothing(self):
        for c in [case([2,2,2],[1,2,3]),case([10,4,1],[0,0,0]),case([10,4,1],[1,2,3],[0,0,0])]:
            z,s,_=solve(c,dt=1.,footprint='full')
            np.testing.assert_array_equal(z,c['bed'])
            np.testing.assert_array_equal(s,c['sed'])

    def test_small(self):
        # No cover floor in the full graph. The original footprint can omit
        # these nodes entirely, which is a material change to the equation.
        c=case([30,1],[1,2],[1.e-6,0])
        _,s,p=solve(c,dt=1.,footprint='full')
        self.assertLess(s[0],1.e-7)
        self.assertEqual(p['active'],2)
        self.assertEqual(solve(c,dt=1.)[-1]['active'],0)

    def test_root(self):
        for dt in (.1,1.,15000.):
            for b in (.0001,.04,.2,.8,10.):
                c=case([8.,2.],[2.,.1],sed=[b,.05],A=[3,7])
                def residual(x):
                    return x-2*dt*np.clip((b-x/3)*2,0.,1.)*max(6.-x/3-x/7,0.)
                transfer=brentq(residual,0.,b*3,xtol=1.e-14)
                z,s,p=solve(c,dt=dt,footprint='full')
                np.testing.assert_allclose(s,[b-transfer/3,.05+transfer/7],rtol=0,atol=1.e-9)
                self.assertLess(p['residual_m'],1.e-8)

    def test_receive_and_forward(self):
        c=case([3.,2.,1.],[1.,1.,0.],[2.,0.,0.])
        _,s,p=solve(c,dt=10.)
        self.assertEqual(s[-1],0.)
        z,s,p=solve(c,dt=10.,footprint='full')
        self.assertGreater(s[-1],.2)
        self.assertGreater(s[1],0.)

    def test_reversal(self):
        c=case([20.,2.,2.1],[2.,.6,.01],[20.,.1,.1])
        z,s,p=solve(c,dt=4.,footprint='full')
        self.assertGreater(s[-1],.1)

    def test_permutation(self):
        c=case([3.,2.,1.,4.],[.3,1.,0.,2.],[3.,.01,.15,.7],A=[2,30,4,5])
        z,s,p=solve(c,dt=150.,footprint='full')
        for k in ('bed','mob','sed','area'):c[k]=c[k][::-1]
        c['bed']=c['bed']+20000.
        a,b,q=solve(c,dt=150.,footprint='full')
        np.testing.assert_allclose(a[::-1]-20000.,z,rtol=0.,atol=1.e-9)
        np.testing.assert_allclose(b[::-1],s,rtol=0.,atol=1.e-9)

    def test_random(self):
        rng=np.random.default_rng(2509)
        n=6
        for _ in range(50):
            c=case(rng.normal(size=n),10**rng.uniform(-3,1,n),rng.uniform(.02,1.2,n),
                   rng.uniform(.5,2.,n),itertools.combinations(range(n),2))
            c['pot']=rng.normal(size=n)
            dt=float(rng.uniform(.2,3.))
            def dense(x):
                h=c['bed']-c['sed']+c['pot']+x
                q=dt*(c['mob']*np.clip(x*2,0.,1.))[:,None]*np.maximum(h[:,None]-h[None,:],0.)
                return c['area']*(x-c['sed'])+q.sum(1)-q.sum(0)
            ref=root(dense,c['sed'],tol=1.e-11)
            self.assertLess(abs(dense(ref.x)).max(),1.e-8)
            _,s,_=solve(c,dt=dt,footprint='full')
            np.testing.assert_allclose(s,ref.x,rtol=0.,atol=1.e-8)

    def test_invalid_or_exhausted(self):
        c=case([2,1],[10,3],[.03,.005])
        with self.assertRaises(ArithmeticError):solve(c,dt=4,limit=0)
        with self.assertRaises(ValueError):solve(c,dt=0.)
        c['sed'][0]=-1
        with self.assertRaises(ValueError):solve(c,dt=1.)
