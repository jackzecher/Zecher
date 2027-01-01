"""Test limits on remaining local material with unit column examples."""
import unittest
import numpy as np
from track16 import Pile,STAGES


class Local(unittest.TestCase):
    def start(self):
        self.a = np.array([1.,2.])
        self.z = np.array([.4,2.4])
        self.u = np.array([1.,3.])
        self.p = Pile(np.arange(2),self.a,self.z,self.z,self.u,0.,1.)
        return self.p

    def go(self,change,sea=0.):
        self.z = self.z+change
        self.u = self.u+change
        p = self.p
        p.observe(STAGES[len(p.row['stages'])],self.z,self.u,sea)
        return p.row['stages'][-1]

    def test_cut_and_replenish(self):
        self.start()
        self.assertEqual(self.go([-.5,-1.])[:4],[4.5,4.5,2.5,2.5])
        self.assertEqual(self.go([.5,1.])[:4],[4.5,4.5,0.,0.])
        self.assertEqual(self.go([0.,-.5])[:4],[3.5,4.5,1.,0.])

    def test_new_cover_removed(self):
        self.start()
        self.go([0.,2.])
        self.assertEqual(self.go([0.,-2.])[:4],[3.,7.,4.,0.])

    def test_censored(self):
        p = self.start()
        self.go([0.,0.])
        self.go([-.25,-1.])
        row = p.finish()
        self.assertEqual(row['examples'][1]['i'],1)
        self.assertEqual(row['examples'][1]['score'],2.)
        self.assertEqual(len(row['stages']),2)

    def test_higher_water(self):
        self.start()
        v = self.go([0.,0.],1.)
        np.testing.assert_allclose(v,[7.,7.,0.,0.,5.2,2.8,2.,5.2,0.,0.])

    def test_loss_and_recovery_of_height(self):
        self.start()
        self.go([-.9,0.])
        v = self.go([.9,0.])
        np.testing.assert_allclose(v[4:8],[5.2,5.2,3.,4.8])

    def test_no_events(self):
        a = np.array([1.])
        p = Pile(np.array([],dtype=int),a,a,a,a,0.,1.)
        for name in STAGES:
            p.observe(name,a,a,0.)
        self.assertEqual(p.finish()['examples'],[])
        self.assertEqual(p.row['count'],0)
