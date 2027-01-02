"""Independent prescribed-curve, analytical crossing and calendar checks."""
import math
import sys
import unittest

import numpy as np
from scipy.integrate import quad

from early import ROOT, verify_clock, approximation
from forcing import KNOTS, branch, sea, pieces, integrate
from late import evaluation

sys.path.insert(0,str(ROOT/'engine'))
import world


class Forcing(unittest.TestCase):
    def test_direct_model(self):
        rng=np.random.default_rng(41125)
        times=[r for t in KNOTS for r in (t-.01,t,t+.01) if r<=0]
        times.extend(rng.uniform(-11e6,0,2000))
        times.extend(rng.uniform(-900000.,-140000.,1000))
        self.assertLess(max(abs(world.sealevel(t)-sea(t)) for t in times),5e-10)
        self.assertEqual(len(verify_clock()),865)

    def test_late_plateau_and_coincidence(self):
        for z,y,h in [(0.,0.,0.),(-1.,7000.,7000.),(1.,0.,0.)]:
            v=integrate(-7000,0,z)
            self.assertEqual((v.years,v.head_m_years),(y,h))
        for a,b,p in pieces(-140000,0):
            self.assertTrue(p.linear)
            self.assertEqual(integrate(a,b,sea(a),sea(b)).spans,())

    def test_rising_and_falling_bed(self):
        a=integrate(-6000.,0.,-4.,8.)
        b=integrate(-6000.,0.,8.,-4.)
        self.assertEqual(a.spans,((-6000.,-4000.),))
        self.assertEqual(b.spans,((-2000.,0.),))
        for e in (a,b):
            self.assertEqual((e.years,e.head_m_years),(2000.,4000.))

    def test_late_peak_touch(self):
        v=integrate(-130000,-119500,5.)
        self.assertEqual(v.spans,())
        # Two direct linear intersections, on the 93 m rise and 50 m fall.
        v=integrate(-130000,-119500,0.)
        self.assertAlmostEqual(v.years,7000*3/93+6000+1200)
        self.assertAlmostEqual(v.head_m_years,7000*3/93*1.5+6000*4+1200*2.5)
        self.assertEqual(v.unresolved_years,0.)
        self.assertEqual(len(v.spans),1)

    def test_branch_ownership(self):
        a,b=-2725000,-2700000
        v=integrate(a,b,-20.)
        self.assertEqual(v.years,25000)
        self.assertEqual(approximation(a,b,-20.,-20.,v,1)['y'],0.)
        # A fully wet control on each branch includes all one-sided limits.
        for l,r,p in pieces(-3050000,0):
            self.assertAlmostEqual(integrate(l,r,-200.).years,r-l)
            ref,_=quad(world.sealevel,l,r,epsabs=1e-6,epsrel=1e-11,limit=256)
            self.assertLess(abs(ref/(r-l)-p.mean(l,r)),1e-9)

    def test_early_tangent(self):
        # Choose a local maximum of the old branch minus an affine bed.
        # sin(k*t) near -1 gives negative curvature for the old forcing.
        t=-41000.*80.25
        p=branch(t)
        m=sum(w*a*math.cos(w*t) for a,w in p.waves)
        for dz in (1e-6,-1e-6):
            b0=p.height(t)-m*4000+dz
            b1=p.height(t)+m*4000+dz
            e=integrate(t-4000,t+4000,b0,b1)
            if dz<0:
                self.assertEqual(len(e.spans),1)
                self.assertLess(e.spans[0][0],t)
                self.assertGreater(e.spans[0][1],t)
                self.assertLess(e.years,10.)
                self.assertGreater(e.head_m_years,0.)
            else:
                self.assertEqual(e.spans,())

    def test_regimes_and_straddles(self):
        # Dense midpoint Riemann checks on an independently evaluated curve.
        trials=((-4080000,-3890000,2,-14),(-2750123,-2509789,-23,-8),
                (-1800123,-1671210,-49,-63),(-1020012,-875320,-72,-16),
                (-788123,-672817,-15,-74),(-546100,-502019,-38,-40),
                (-160123,-119401,-35,2),(-24990,-1052,-52,-6))
        for a,b,b0,b1 in trials:
            e=integrate(a,b,b0,b1)
            n=30000
            dt=(b-a)/n
            times=a+(np.arange(n)+.5)*dt
            excess=np.fromiter(map(world.sealevel,times),float)-np.linspace(
                b0+(b1-b0)/n*.5,b1-(b1-b0)/n*.5,n)
            self.assertLess(abs(np.count_nonzero(excess>0)*dt-e.years),dt*(len(e.spans)+1))
            self.assertLess(abs(np.mean(np.maximum(excess,0))-e.head_m_years/(b-a)),.003)
            self.assertLess(e.unresolved_years,.001)
            self.assertLess(e.unresolved_m_years,1e-7)
            c=a+.3879*(b-a)
            z=b0+.3879*(b1-b0)
            l=integrate(a,c,b0,z)
            r=integrate(c,b,z,b1)
            self.assertLess(abs(e.years-l.years-r.years),.0001)
            self.assertLess(abs(e.head_m_years-l.head_m_years-r.head_m_years),1e-6)

    def test_archival_vector_operator(self):
        rng=np.random.default_rng(20270101)
        z0,z1=rng.uniform(-150,125,size=(2,200))
        a,b=-138750,0
        y,h=evaluation(a,b,z0,z1)
        obs=[integrate(a,b,r,s) for r,s in zip(z0,z1)]
        np.testing.assert_allclose(y,[o.years for o in obs],atol=1e-7,rtol=0)
        np.testing.assert_allclose(h,[o.head_m_years for o in obs],atol=1e-7,rtol=0)

    def test_irregular_clock(self):
        # Last 750 yr step is truncated to 500 yr. Refining a window keeps
        # the same dates and is not identical to rerunning a finer history.
        sizes=[b-a for s,a,b in verify_clock() if s==5]
        self.assertEqual(sizes,[750]*50+[500])

    def test_rejected(self):
        for args in ((1,0,0),(-5000,3,0),(-11000001,0,0),(-300,-300,0),
                     (-200,0,math.nan),(-200,0,1,math.inf)):
            with self.assertRaises(ValueError):
                integrate(*args)
        with self.assertRaises(ValueError):
            integrate(-300,0,0,tol=0.)


if __name__=='__main__':
    unittest.main()
