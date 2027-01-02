import unittest
import numpy as np
from census import runoff,geometry,polygon,topology


class Check(unittest.TestCase):
    def test_units(self):
        self.assertEqual(runoff(252480.),.008)
        self.assertEqual(runoff(946800.),.030)

    def test_planar(self):
        a,v=geometry(np.array([[2.,2.,2.],[1.,-1.,-1.],[-1.,-1.,-1.],[0.,0.,0.],[1.,0.,0.]]),np.ones(5))
        np.testing.assert_allclose(a,[1.,.25,0.,0.,1.])
        np.testing.assert_allclose(v,[2.,1/12,0.,0.,1/3])

    def test_independent(self):
        rng=np.random.default_rng(9174)
        xy=np.array([[0.,0.],[2.,0.],[0.,1.]])
        cases=np.vstack([rng.normal(size=(3200,3)),rng.integers(-1,2,size=(300,3)),[-100.,1.e-6,1.e-9]])
        a,b=geometry(cases,np.ones(len(cases)))
        x,y=np.array([polygon(xy,d) for d in cases]).T
        np.testing.assert_allclose([a,b],[x,y],rtol=1.e-7,atol=1.e-14)

    def test_bridge(self):
        near=lambda i:({1},{0,2},{1})[i]
        self.assertEqual(topology([0,2],near,[]),(2,0))
        self.assertEqual(topology([0,1,2],near,[]),(1,0))

    def test_hole(self):
        t=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        near=lambda i:set(t[(t==i).any(axis=1)].ravel())-{i}
        self.assertEqual(topology(range(4),near,t),(1,1))
        self.assertEqual(topology(range(5),near,t),(1,0))
        self.assertEqual(topology([],near,t),(0,0))


if __name__=='__main__':unittest.main()
