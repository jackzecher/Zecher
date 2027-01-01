"""T4 water, settling, junction and storage tests with a scalar oracle."""
from types import SimpleNamespace
import math,unittest
import numpy as np
from scipy.optimize import brentq
from delivery import convey,retain


class Delivery(unittest.TestCase):
    def test_pond_unfilled(self):
        self.assertEqual(retain(13.,2.,17.,1,1,1,1,1,.5,.1),(13.,2.))

    def test_gravity_source(self):
        self.assertEqual(retain(0.,4.,0.,1.,1.,1.,1.,1.,.5,.5),(0.,4.))

    def test_settling_in_pond(self):
        # One time and area unit, Ks=Kt=1. Zero surface slope and one unit
        # of water released give two units retained solid from four received.
        water,grains = retain(6.,4.,7.,1.,1.,1.,1.,1.,.5,0.)
        self.assertAlmostEqual(water,5.)
        self.assertAlmostEqual(grains,2.)

    def test_high_power(self):
        self.assertEqual(retain(1.e5,1.,0.,1.,1.,1.,1.,1.,.5,.1),(0.,0.))

    def test_independent_water_root(self):
        rng = np.random.default_rng(23)
        for _ in range(256):
            u,v,h,dt,A,ks,kt,qc,slope = 10.**rng.uniform(-2,3,9)
            stored,grains = retain(u,v,h,dt,A,ks,kt,qc,.5,slope)
            def through(w):
                q = w/dt
                capacity = kt*q*math.sqrt(q)*(-math.expm1(-q/qc))*slope
                d = max(0.,v-capacity*dt)*A*ks/(A*ks+kt*q)
                return w-max(0.,u-max(0.,h-d))
            expected = brentq(through,0.,u,xtol=1.e-13)
            self.assertLess(abs(u-stored-expected),1.e-9)
            self.assertLessEqual(stored,u)
            self.assertLessEqual(grains,v)
            self.assertGreaterEqual(grains,0.)
            self.assertGreaterEqual(stored,0.)
            self.assertLessEqual(stored,max(0.,h-grains)+1.e-11)

    def test_two_inlets_one_outlet(self):
        M = SimpleNamespace(N=4,area=np.ones(4))
        x = dict(H=np.zeros(4),Ks=np.ones(4),qc=np.ones(4))
        route = (np.array([0,0,0,1]),np.array([3.,3.,2.,1.]),
                 np.array([2,2,3,3]),np.ones(4),np.array([3,2,0,1]))
        b = np.array([3.,3.,1.,0.])
        grains = np.array([.2,.3,0.,.1])
        water = np.array([7.,5.,0.,20.])
        for flip in (False,True):
            if flip:
                route[-1][2:] = (1,0)
            hold,drop,load,flow,info = convey(M,x,b,route,grains,water,1.,dict(Kt=1.,m=.5),True)
            self.assertAlmostEqual(load[-1],.6)
            self.assertAlmostEqual(flow[-1],31.)
            self.assertEqual(info['active'],3)
            self.assertEqual(hold[2],1.)
            self.assertEqual(drop.sum(),0.)

    def test_stored_water_is_not_duplicated(self):
        m = SimpleNamespace(N=3,area=np.ones(3))
        x = dict(H=np.zeros(3),Ks=np.ones(3),qc=np.ones(3))
        route = (np.array([0,0,1]),np.array([5.,5.,4.]),np.array([1,2,2]),
                 np.ones(3),np.array([2,1,0]))
        old = np.array([3.,0.,0.])
        now,_,_,flow,_ = convey(m,x,np.array([4.,5.,2.]),route,np.zeros(3),
                               old,1.,dict(Kt=1.,m=.5))
        self.assertEqual(now.sum(),1.)
        self.assertEqual(flow[2],2.)
        self.assertEqual(old.sum(),3.)


if __name__=='__main__':
    unittest.main()
