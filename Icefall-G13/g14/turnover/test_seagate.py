"""Analytic checks of salt-water connection and first-contact delivery."""
import unittest
import numpy as np
from seagate import (accumulate,root,occupation,release,transport,tracer,distance,sample)
from minimax import spill


class Duration(unittest.TestCase):
    def test_rise_and_ebb(self):
        h = np.array([-1.,0.,.1,.55,.81,1.,1.5])
        for f in (lambda t: t,lambda t:1.-t):
            np.testing.assert_allclose(occupation(h,[0.,1.],f),np.clip(1.-h,0,1),atol=1.e-14)

    def test_repeated_contacts(self):
        h = np.linspace(-1.,1.,61)
        expect = np.arccos(h)/np.pi
        np.testing.assert_allclose(occupation(h,[0.,1.,2.,3.,4.],lambda x:np.cos(x*np.pi)),
                                   expect,atol=2.e-12)

    def test_terminal_jump(self):
        h = np.array([-1.,0.,2.,4.])
        wet = occupation(h,[0.,20.],lambda t:3.)
        np.testing.assert_array_equal(wet,[1.,1.,1.,0.])
        for n in (1,10,100,1000):
            ends = np.full(n,3.)
            ends[-1] = 0.
            np.testing.assert_allclose(wet-sample(h,ends),[0,1/n,1/n,0],atol=1.e-15)

    def test_low_basin_behind_ice_pass(self):
        # Submerged height minus flotation corresponds to a 2 m opening.
        u,v = np.array([0,1,2]),np.array([1,2,3])
        z = np.array([-100.,-3.,-5.,3.])
        thickness = np.array([0.,5.6,0.,0.])
        _,h = spill(4,u,v,[1,0,0,0],z+thickness/1.12,np.zeros(4),-20.)
        np.testing.assert_allclose(h,[-20.,2.,2.,3.])
        np.testing.assert_allclose(occupation(h,[0.,4.],lambda t:t),[1.,.5,.5,.25])


class Delivery(unittest.TestCase):
    def test_split(self):
        parent = np.array([0,0,1,1])
        local = np.array([[0.,0.],[1.,2.],[2.,5.],[4.,7.]])
        wet = np.array([1.,.75,.5,0.])
        flux = accumulate(parent,local)
        answer,direct,err = release(parent,local,flux,wet)
        expect = np.array([[1.75,3.5],[4.25,8.],[1.,2.5],[0.,0.]])
        np.testing.assert_allclose(answer,expect)
        np.testing.assert_allclose(direct,[1.75,4.])
        np.testing.assert_allclose(err,0.)

    def test_independent_packets(self):
        rng = np.random.default_rng(720)
        for _ in range(18):
            p = np.r_[0,rng.integers(0,np.arange(1,90))]
            h = [0.]
            for i in range(1,len(p)):
                h.append(h[p[i]]+rng.uniform(0.,1.))
            h = np.array(h)
            levels = rng.random(31)*4
            local = rng.random((len(h),2))
            q = accumulate(p,local)
            out,_,_ = release(p,local,q,sample(h,levels))
            expected = np.mean([transport(p,local,h<level) for level in levels],axis=0)
            np.testing.assert_allclose(out,expected,atol=2.e-12)

    def test_unrepresented_load(self):
        p = np.array([0,0,1,3])
        a,missing = tracer(p,np.array([0.,1.,3.,0.]),np.array([2.,0.,0.,4.]))
        self.assertEqual(missing,4.)
        np.testing.assert_array_equal(a[:,1],[0.,.5,1.5,0.])

    def test_cycle(self):
        with self.assertRaises(ValueError):
            root(np.array([0,2,1]))
        with self.assertRaises(ValueError):
            accumulate(np.array([1,0]),np.ones((2,1)))
