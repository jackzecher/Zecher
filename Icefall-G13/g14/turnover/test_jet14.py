"""Inflow cases with independently prescribed terminal discharge."""
import unittest
import numpy as np
from jet14 import inflow,vector


class Jet(unittest.TestCase):
    def setUp(self):
        self.xy = np.array([[-1.,0.],[0.,-1.],[0.,0.],[0.,1.],[1.,1.]])
        self.x = dict(rec=np.array([2,2,2,3,4]),ocean=np.array([0,0,1,1,1]),
                      Q=np.array([3.,4.,7.,0.,0.]),oc2=np.array([0,0,1,1,1]))

    def case(self,r,passed,w=0.,hold=0.):
        r = np.array(r)
        water = np.array([0.,0.,14.,w,0.])
        stored = np.array([0.,0.,hold,0.,0.])
        return inflow(self.xy,self.x,r,r==np.arange(5),water,stored,np.array(passed),2.)

    def test_unchanged_two_branches(self):
        new,old,mask,d = self.case([2,2,2,3,4],[0,0,14,0,0])
        np.testing.assert_array_equal(new,old)
        np.testing.assert_array_equal(new[2],[3.,4.,7.])
        self.assertFalse(mask.any())

    def test_mouth_moves(self):
        new,old,mask,d = self.case([2,2,3,3,4],[0,0,0,14,0])
        np.testing.assert_array_equal(new[3],[0.,7.,7.])
        np.testing.assert_array_equal(new[2],0.)
        np.testing.assert_array_equal(np.flatnonzero(mask),[2,3])

    def test_storage_retained(self):
        new,old,mask,d = self.case([2,2,3,3,4],[0,0,0,10,0],hold=4.)
        self.assertEqual(d['rerouted_m3'],10.)
        np.testing.assert_array_equal(new[3],[0.,5.,5.])

    def test_tide_covers_donor(self):
        new,old,mask,d = self.case([0,2,2,3,4],[0,0,14,0,0])
        self.assertEqual(d['submerged_m3'],6.)
        np.testing.assert_array_equal(new[2],[0.,4.,4.])

    def test_old_water_now_at_sea(self):
        new,old,mask,d = self.case([2,2,2,3,4],[0,0,14,8,0],w=8.)
        self.assertEqual(d['quiet_m3'],8.)
        np.testing.assert_array_equal(new[3],0.)

    def test_wrong_outlet_rejected(self):
        with self.assertRaises(AssertionError):
            self.case([2,2,3,3,4],[0,0,0,13,1])

    def test_reversed_donor_rejected(self):
        with self.assertRaises(ValueError):
            vector(self.xy,np.array([0]),np.array([1]),np.array([-1.]))
