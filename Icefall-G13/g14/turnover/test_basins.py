"""Independent storage inversions and manual spill histories for T7."""
import unittest
import numpy as np
from scipy.optimize import brentq
from basins import Basins,level


def chain(z,area=None,flip=False):
    n = len(z)
    k = np.arange(n-1)
    return Basins(z,np.ones(n) if area is None else area,0.,np.arange(n)==0,
                  k,k+1,np.ones(n-1),flip)


class Tests(unittest.TestCase):
    def test_upstream_only(self):
        m = chain([0,4,1,2,1])
        for supply,want in [(0,[0,0,0,0,0]),(.5,[0,0,0,0,.5]),(1.5,[0,0,.5,0,1]),
                            (5,[0,0,2,1,2]),(9,[0,0,3,2,3])]:
            d,r = m.fill(np.array([0,0,0,0,supply]))
            np.testing.assert_allclose(d,want)
            self.assertAlmostEqual(r['sea_m3'],max(0,supply-8))

    def test_low_lake_in_way_to_sea(self):
        m = chain([0,2,1,4,0])
        d,r = m.fill(np.array([0.,0.,0.,0.,4.8]))
        np.testing.assert_allclose(d,[0,0,.8,0,4])
        self.assertAlmostEqual(r['sea_m3'],0.)

    def test_area_in_storage(self):
        m = chain([0,10,1,3,2],[1,1,3,5,2])
        d,r = m.fill(np.array([0.,0.,2.,0.,9.]))
        np.testing.assert_allclose(d,[0,0,2.3,.3,1.3])
        self.assertAlmostEqual(r['held_m3'],11.)

    def test_three_sinks_portal(self):
        m = chain([0,12,1,5,1,8,0])
        d,r = m.fill(np.array([0.,0.,0.,0.,0.,0.,9.]))
        # Pass at 8 enters the middle basin. Its own crest is 5.
        np.testing.assert_allclose(d,[0,0,0,0,1,0,8])
        self.assertAlmostEqual(r['held_m3'],9.)

    def test_no_storage(self):
        m = chain([0,2,3,4,5])
        d,r = m.fill(np.ones(5))
        self.assertAlmostEqual(r['sea_m3'],5.)
        self.assertAlmostEqual(d.sum(),0.)

    def test_inverse(self):
        rng = np.random.default_rng(91)
        for _ in range(100):
            n = int(rng.integers(1,70))
            z = rng.integers(-90,90,n).astype(float)
            a = np.exp(rng.uniform(-3,3,n))
            v = 10.**rng.uniform(-4,5)
            solution = brentq(lambda h:np.maximum(0.,h-z)@a-v,z.min(),z.max()+v/min(a)+1.)
            self.assertAlmostEqual(level(z,a,v),solution,places=8)

    def test_enumerated_line_flood(self):
        rng = np.random.default_rng(285)
        for j in range(90):
            n = int(rng.integers(3,55))
            h = np.r_[0.,rng.integers(0,20,n)]
            a = rng.uniform(.1,2.,n+1)
            m = chain(h,a,flip=j%2==0)
            # One path to the sea. Running maximum gives the independent sill.
            capacity = np.maximum.accumulate(h)-h
            np.testing.assert_allclose(m.limit,capacity)
            depth,info = m.fill(np.full(n+1,100.))
            np.testing.assert_allclose(depth,capacity)
            self.assertAlmostEqual(info['sea_m3'],(n+1)*100.-capacity@a,places=8)
            source = rng.uniform(0.,4.,n+1)
            a1,s1 = m.fill(source)
            a2,s2 = m.fill(source,True)
            np.testing.assert_allclose(a1,a2,atol=1.e-9)
            self.assertAlmostEqual(s1['sea_m3'],s2['sea_m3'],places=7)

    def test_bad_input(self):
        m = chain([0,3,2])
        with self.assertRaises(ValueError):
            m.fill(np.array([1.,-2.,1.]))
        with self.assertRaises(ValueError):
            m.fill(np.array([1.,float('nan'),1.]))
