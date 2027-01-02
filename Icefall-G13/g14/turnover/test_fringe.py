"""Adverse cases for the explicit inland-ice stress test."""
import ctypes as ct
from types import SimpleNamespace
import unittest
import numpy as np
from fringe import Separated


class Separation(unittest.TestCase):
    def setUp(self):
        self.mesh = SimpleNamespace(p=np.array([0,1,3,5,6]),nb=np.array([1,0,2,1,3,2]))
        self.ocean = np.array([1,0,0,0],dtype='u1')
        self.fields = np.zeros((5,4))
        def ptr(x):
            return x.ctypes.data_as(ct.c_void_p)
        self.args = [4,None,None,None,None,ptr(self.ocean),None,None,0.,1.,
                     *[ptr(v) for v in self.fields]]

    def attack(self,fn):
        return Separated(self.mesh,np.array([3]),fn)(*self.args)

    def test_no_contact(self):
        self.assertEqual(self.attack(lambda *args:0.),0.)

    def test_opening_contact(self):
        self.ocean[2] = 1
        with self.assertRaisesRegex(ValueError,'opening marine'):
            self.attack(lambda *args:1.)

    def test_new_contact(self):
        def step(*args):
            self.ocean[2] = 1
        with self.assertRaisesRegex(ValueError,'advancing front'):
            self.attack(step)

    def test_ice_stock(self):
        def step(*args):
            self.fields[1,-1] += .001
        with self.assertRaisesRegex(ValueError,'under ice'):
            self.attack(step)

    def test_under_ice_source(self):
        self.fields[3,-1] = .1
        with self.assertRaisesRegex(ValueError,'river source'):
            self.attack(lambda *args:0.)
