"""Check event-time semantics, restoration, clock isolation and branch controls."""
from types import SimpleNamespace
import unittest
import numpy as np
from boundary17 import interval,forcing,T,level


class Limit(unittest.TestCase):
    def setUp(self):
        self.world = SimpleNamespace(sealevel=lambda t:-78. if t>=T else float(level(t)))
        self.world.cold = lambda t:max(0.,-self.world.sealevel(t)/125.)
        self.original = self.world.sealevel,self.world.cold

    def test_three_rules(self):
        w = self.world
        left,right = forcing(w)
        for rule,z,temp in [('left',left,left),('cold_fixed',left,right),('original',right,right)]:
            with interval(w,rule) as (sea,cold):
                self.assertEqual(w.sealevel(T),z)
                self.assertEqual(w.sealevel(T),sea)
                self.assertEqual(w.cold(T),-temp/125.)
                self.assertEqual(w.cold(T),cold)
                for t in (T-3125.,T-1562.5,np.nextafter(T,-np.inf),T+1.):
                    self.assertEqual(w.sealevel(t),self.original[0](t))
                    self.assertEqual(w.cold(t),max(0.,-self.original[0](t)/125.))
            self.assertEqual((w.sealevel,w.cold),self.original)

    def test_failure_restores_both(self):
        with self.assertRaises(ValueError):
            with interval(self.world,'left'):
                raise ValueError('interrupted')
        self.assertEqual((self.world.sealevel,self.world.cold),self.original)

    def test_missing_calls_fail(self):
        with self.assertRaises(AssertionError):
            with interval(self.world,'left'):
                self.world.sealevel(T)
        self.assertEqual((self.world.sealevel,self.world.cold),self.original)

    def test_unknown_rule(self):
        with self.assertRaises(AssertionError):
            with interval(self.world,'extrapolate'):
                pass

    def test_if_sea_is_continuous_do_not_intervene(self):
        self.world.sealevel = lambda t:float(level(t))
        with self.assertRaises(AssertionError):
            forcing(self.world)
