"""Independent link selection and exact two-column backward Euler checks."""
import unittest
from types import SimpleNamespace
import numpy as np
from drift8 import Grade,stretch,check_transition


class Links(unittest.TestCase):
    def test_marine_ice_and_self(self):
        x = dict(rec=np.array([1,2,3,4,5,6,7,7]),Q=np.arange(1.,9.),
                 ocean=np.array([0,0,0,1,0,0,0,0]),mode=np.array([0,0,0,0,0,1,0,0]))
        a = np.array([0.,.08,.25,3.,6.,7.,9.,8.])
        b = np.array([1.,2.,1.,4.,3.,4.,0.,1.])
        q = Grade(x)
        self.assertEqual(list(q.i),[0,1,6])
        self.assertEqual(q.flow,10.)
        result = q.transition(a,b)
        self.assertEqual(result['after'],[2,8.])
        self.assertEqual(result['before'],[1,2.])
        self.assertEqual(result['new'],[2,8.])
        self.assertEqual(result['repaired'],[1,2.])
        check_transition(result,q.flow)
        result['new'][1] += .1
        with self.assertRaises(AssertionError):
            check_transition(result,q.flow)


class Direct:
    def __init__(self):
        self.iterations = []

    def __call__(self,i,j,a,b,area,rhs):
        assert len(i)==len(j)==1 and i[0]==0 and j[0]==1
        aa,bb = a[0],b[0]
        return np.linalg.solve([[area[0]+aa,-bb],[-aa,area[1]+bb]],rhs)


class Columns(unittest.TestCase):
    def setUp(self):
        self.mesh = SimpleNamespace(area=np.array([8000.,16000.]),p=np.array([0,1,2]),
                                    nb=np.array([1,0]),L=np.array([100.,100.]))
        self.g = np.array([80.,80.])
        self.z = np.array([3.,2.])
        self.s = np.array([2.,2.])
        self.m = np.array([.08,.06])
        self.p = np.zeros(2)

    def move(self,n):
        return stretch(self.mesh,self.z,self.s,self.m,self.p,self.g,n,Direct())

    def test_unequal_areas_and_short_steps(self):
        for n in (1,2,8,64):
            conductance = .08*.8*25000./n
            amount = conductance/(1+conductance*(1/8000.+1/16000.))
            z,s,d = self.move(n)
            np.testing.assert_allclose(z-self.z,[-amount/8000.,amount/16000.],atol=1.e-12)
            np.testing.assert_allclose(z-s,self.z-self.s,atol=1.e-12)
            self.assertAlmostEqual(d['exchange_m3'],amount,places=9)

    def test_dry_source(self):
        self.s[0] = 0.
        z,s,d = self.move(4)
        np.testing.assert_array_equal(z,self.z)
        self.assertEqual(d['exchange_m3'],0.)

    def test_potential_reverses_direction(self):
        self.p[1] = 2.
        z,s,d = self.move(4)
        c = .06*.8*6250.
        self.assertAlmostEqual((z[0]-3.)*8000.,c/(1.+c*3./16000.),places=9)

    def test_independent_thin_cover(self):
        self.s[0] = .08
        z,s,d = self.move(1)
        lo,hi = 0.,640.
        for _ in range(70):
            x = (lo+hi)*.5
            demand = 1600.*2*(.08-x/8000.)*(1.-3.*x/16000.)
            if demand>x:
                lo = x
            else:
                hi = x
        self.assertLess(abs((3.-z[0])*8000.-lo),2.e-5)
        self.assertTrue(0.<s[0]<.08)
