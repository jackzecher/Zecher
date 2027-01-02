"""Counterexamples for raster support, geography, chronological indicators and decomposition."""
import unittest
import numpy as np

import exposure
import residuals as e
import history as h
import reduce as r


class Maps(unittest.TestCase):
    def test_ocean_is_not_elevation(self):
        terrain = np.ones((11,11))
        np.fill_diagonal(terrain[:6,:6], -1.)
        terrain[7,3] = -1.
        ice = np.zeros_like(terrain)
        ocean = h.ocean(terrain, ice, 0.)
        self.assertTrue(ocean[5,5])
        self.assertFalse(ocean[7,3])
        self.assertFalse(h.ocean(terrain, ice, 0., False)[5,5])
        ice[2,2] = 1.12
        self.assertFalse(h.ocean(terrain, ice, 0.)[5,5])
        self.assertFalse(h.ocean(terrain, 0., -2.)[5,5])

    def test_overlap(self):
        row = np.zeros((320,320))
        row[16,16] = row[303,303] = 1.
        y = h.overlap(row)
        np.testing.assert_allclose(y[:2,:2], [[1,1/3],[1/3,1/9]])
        self.assertAlmostEqual(y[-1,-1], 1.)
        self.assertAlmostEqual(y.sum(), 2*16/9)
        mask = y>0
        self.assertAlmostEqual(h.weights(mask)[16,16], 1.)

    def test_adjoint(self):
        rng = np.random.default_rng(1)
        mask = rng.random((384,384)) > .8
        field = rng.normal(size=(320,320))
        forward = (h.overlap(field)*mask).sum()*3600
        backward = (h.weights(mask)*field).sum()*6400
        self.assertLess(abs(forward-backward), 2e-7)

    def test_two_successive(self):
        sea = np.array([[1,1,0], [0,1,0], [1,0,0]],dtype=bool)
        np.testing.assert_equal(h.ever(sea), [1,1,0])
        np.testing.assert_equal(h.consecutive(sea), [0,1,0])

    def test_footprint_boundaries(self):
        z = np.full((384,384), 20.)
        z[30,:] = 2.
        z[33,:] = 200.
        z[40,:] = 60.
        z[45,:] = 120.
        z[50,:] = 0.
        _, masks = r.split(z)
        for row, group in ((30,0),(31,1),(33,3),(40,2),(45,3)):
            self.assertTrue((masks[group,'gentle']|masks[group,'other'])[row,24])
        self.assertEqual(sum(m[50].sum() for m in masks.values()), 0)
        self.assertEqual(sum(m[:,23].sum() for m in masks.values()), 0)

    def test_robust(self):
        old = np.array([.0499,.0501,.022,.12,.2,.01])
        now = np.array([.0501,.0499,.12,.018,.03,.02])
        m = e.route_change(old,now,np.array([1,1,1,1,0,1],bool))
        for k,x in (('lost',2),('added',2),('robust_loss',1),('robust_gain',1)):
            self.assertEqual(m[k].sum(),x)

    def test_concentration(self):
        d = np.array([[-1.,2.,100.],[-5.,0.,-2.]])
        none = e.concentration(d>100., d)
        self.assertEqual(none['cells'],0)
        m = e.concentration(d<101.,d)
        self.assertEqual(m['signed_m3'],94*3600.)
        self.assertAlmostEqual(m['top_share'],100/102.)
        self.assertEqual((m['row'],m['col']),(0,2))
        self.assertIsNone(e.concentration(d<0,d)['top_share'])

    def test_contacts(self):
        flags = dict(c_pond=np.array([0.,1.,0.,1e-11]),
                     c_ocean=np.array([0.,0.,.3,0.]),
                     c_ice=np.array([0.,0.,.5,0.]))
        keep, labels = exposure.contacts(flags)
        np.testing.assert_equal(keep,[1,0,0,1])
        self.assertEqual(labels[:,2].sum(),2)
        flags['c_pond'][2]=.9
        with self.assertRaises(ValueError):
            exposure.contacts(flags)

    def test_net_exchange(self):
        cols = {}
        for k, vals in [('bed',(3,3.1,4.)), ('cum',(2,2,2.3)), ('sed',(1,1.2,2.1)),
                        ('wear',(0,0,0)), ('marine',(4,4,-2)), ('overbank',(1,1,3))]:
            cols.update({j+'_'+k: np.array([z]) for j,z in zip('abc',vals)})
        d = r.material(cols)
        self.assertAlmostEqual(d['remap_S'][0], .2)
        self.assertAlmostEqual(d['dS'][0], .9)
        self.assertAlmostEqual(d['net_rock'][0], -.3)
        self.assertAlmostEqual(d['net_bundle'][0], -6.)
        cols['c_wear'][0] = -1.
        with self.assertRaises(ValueError):
            r.material(cols)


if __name__ == '__main__':
    unittest.main()
