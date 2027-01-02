import unittest
from types import SimpleNamespace as NS
from dataclasses import replace
import numpy as np
from trace import Transfers, matrix, target
from route import assign, route

class Provenance(unittest.TestCase):
    def setUp(self):
        self.rec=np.array([2,4,3,3,4])
        self.order=np.array([4,3,2,1,0])
        self.land=np.arange(5)<3
        self.b=assign(self.rec,self.order,~self.land)
        self.a=Transfers(np.array([0,1,1]),np.array([1,2,4]),np.array([6.,4.,4.]),self.land,
                   np.array([8.,2.,3.,0.,0.]),np.array([2.,0.,7.,0.,4.]),np.array([3.,2.,1.,0.,0.]))
    def test_mixing(self):
        a=self.a
        for batch in (1,3,32):
            g=a.compress(self.b)
            src,dst,m,r=matrix(g,self.b,batch)
            np.testing.assert_array_equal(src,[3,4])
            np.testing.assert_array_equal(dst,[3,4])
            np.testing.assert_array_equal(m,[[8,3],[1,1]])
            np.testing.assert_array_equal(r,a.returned[g.idx])
    def test_double_crossing(self):
        a=replace(self.a,i=np.array([0,1]),j=np.array([1,2]),flux=np.array([6.,6.]),
                  released=np.array([6.,0.,0.,0.,0.]),returned=np.array([0.,0.,6.,0.,0.]))
        g=a.compress(self.b)
        _,_,m,r=matrix(g,self.b)
        np.testing.assert_array_equal(m,[[6,0]])
        self.assertEqual(a.flux.sum(),12)
    def test_duality(self):
        a=self.a
        fast=np.array([1.5,2.,0.,0.,0.])
        Q=route(self.rec,self.order,~a.land,fast+a.returned)
        m=NS(graph=a.compress(self.b),links=a,fast=fast,discharge=Q,rec=self.rec,order=self.order)
        for i in range(5):self.assertEqual(target(m,i).delta,0.)
        np.testing.assert_array_equal(target(m,2).slow,[5.,1.,3.,0.,0.])
        self.assertEqual(target(m,4).direct,4.)
        self.assertEqual(target(m,0).slow.sum(),2.)
    def test_dry(self):
        z=np.zeros(5)
        a=replace(self.a,i=self.a.i[:0],j=self.a.j[:0],flux=self.a.flux[:0],released=z,returned=z)
        g=a.compress(self.b)
        self.assertEqual(matrix(g,self.b)[2].size,0)
    def test_wrong_graph(self):
        for changes in [dict(flux=-self.a.flux),dict(head=np.zeros(5)),
                        dict(returned=np.zeros(5)),dict(j=np.array([1,0,4])),
                        dict(i=np.array([4,1,1]))]:
            with self.assertRaises(ValueError):replace(self.a,**changes).compress(self.b)
    def test_residual(self):
        a=replace(self.a,released=self.a.released+np.array([0.,1.e-8,0.,0.,0.]))
        g=a.compress(self.b)
        _,_,m,r=matrix(g,self.b)
        self.assertLessEqual(abs(r-a.returned[g.idx]).sum(),g.l1+g.numerical_floor)
        self.assertAlmostEqual(m.sum(),13.+1.e-8,places=12)

if __name__=='__main__':unittest.main()
