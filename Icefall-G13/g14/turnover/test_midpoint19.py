import unittest
from types import SimpleNamespace
import numpy as np
from midpoint19 import sample,distance


def synthetic():
    def level(t):
        return -78. if t>=0. else -19.+.01*t
    return SimpleNamespace(sealevel=level,cold=lambda t:max(0.,-level(t)/125.))


class TestSampler(unittest.TestCase):
    def test_jump(self):
        w = synthetic()
        for phase,expected in [(1.,-78.),(.5,-19.5)]:
            previous = w.sealevel,w.cold
            with sample(w,0.,100.,phase) as (t,h,c):
                self.assertEqual(t,100.*(phase-1))
                self.assertEqual(h,expected)
                self.assertEqual(w.sealevel(0.),expected)
                self.assertEqual(w.sealevel(0.),expected)
                self.assertEqual(w.cold(0.),-expected/125.)
                self.assertEqual(w.cold(0.),c)
            self.assertEqual((w.sealevel,w.cold),previous)

    def test_failure_restores_forcing(self):
        w = synthetic()
        old = w.sealevel,w.cold
        with self.assertRaises(AssertionError):
            with sample(w,0.,32.,.5):
                w.sealevel(1.)
        self.assertEqual((w.sealevel,w.cold),old)

    def test_omitted_forcing_detected(self):
        with self.assertRaises(AssertionError):
            with sample(synthetic(),0.,3.,.5):
                pass

    def test_no_advance_or_extrapolation(self):
        for dt,phase in [(0.,1.),(1.,1.25),(-2.,.5)]:
            with self.assertRaises(ValueError):
                with sample(synthetic(),0.,dt,phase):
                    pass

    def test_compensating_exposure(self):
        m = SimpleNamespace(area=np.array([4.,4.,1.]))
        a = np.array([0.,1.,2.]),np.array([False,True,True])
        b = np.array([1.,0.,2.]),np.array([True,False,True])
        delta = distance(m,a,b)
        self.assertEqual(delta['signed_m3'],0.)
        self.assertEqual(delta['abs_m3'],8.)
        self.assertEqual(delta['sea_delta_km2'],8.e-6)
        self.assertEqual(distance(m,a,a)['max_m'],0.)
