import unittest
import numpy as np
from route import assign,route,exchange,ledger,census,leakage,YR
from types import SimpleNamespace

class Supply(unittest.TestCase):
    def setUp(self):
        self.oc=np.array([1,1,0,0,0,0],bool)
        self.r=np.array([0,0,0,1,2,3])
        self.ord=np.arange(6)
        self.b=assign(self.r,self.ord,self.oc)
        self.q=np.array([0.,0.,12.,9.,1.,5.])
    def test_sea_stops(self):
        np.testing.assert_array_equal(self.b,[0,1,0,1,0,1])
        np.testing.assert_array_equal(route(self.r,self.ord,self.oc,self.q),[13.,14.,13.,14.,1.,5.])
    def test_invalid(self):
        for r,idx in [(np.array([0,0,2,1,2,3]),self.ord),(self.r,self.ord[::-1]),
                       (self.r,np.array([0,1,2,3,3,5])),(np.array([0,0,8,1,2,3]),self.ord)]:
            with self.assertRaises(ValueError):assign(r,idx,self.oc)
    def test_divide(self):
        p=np.array([0,0,0,1,2,2,2])
        a=np.ones(6)
        h=np.array([0.,0.,9.,6.,12.,14.])
        ex,im=exchange(self.b,p,np.array([3,2]),np.ones(2),h,a,a,h,self.oc)
        np.testing.assert_array_equal(ex,[3.,0.,0.,0.,0.,0.])
        np.testing.assert_array_equal(im,[0.,3.,0.,0.,0.,0.])
        terms=dict(precip=self.q*2,fast=self.q*.5,slow=self.q*.5,evap=self.q*.75,storage_change=self.q*.25)
        out=np.array([10.,17.,0.,0.,0.,0.])
        self.assertEqual(ledger(self.b,self.oc,terms,ex,im,out)['annual']['max_ratio'],0.)
        bad=out+np.array([1.,-1.,0.,0.,0.,0.])
        ans=ledger(self.b,self.oc,terms,ex,im,bad)
        self.assertEqual(ans['annual']['global_m3_per_year'],0.)
        self.assertEqual(ans['annual']['over_point_one_percent'],2)
    def test_zeroinflow(self):
        np.testing.assert_array_equal(route(self.r,self.ord,self.oc,self.q*0),self.q*0)
    def test_visibility(self):
        mode=np.zeros(6,int);mode[5]=1
        local=self.q*YR/200
        q=route(self.r,self.ord,self.oc,local)
        got=census(self.r,mode,self.oc,q,local,q,np.ones(6))
        self.assertEqual(got['first_links']['nodes'],2)
        self.assertEqual(got['first_from_ice']['nodes'],1)
        self.assertEqual(got['highest_starts'][0]['ice_Ls'],25.)
        self.assertEqual(got['highest_starts'][1]['small_Ls'],5.)
        out=leakage(SimpleNamespace(drain=mode),local,mode,self.oc,q)
        self.assertEqual(out['small_drawn']['all_m3yr'],local[2]+local[3])
    def test_drain(self):
        h=np.array([0.,0.,6.,1.,12.,14.])
        p=np.array([0,0,0,1,2,2,2])
        a=np.ones(6)
        for closed in [False,True]:
            fixed=self.oc.copy()
            fixed[2]=closed
            ex,im=exchange(self.b,p,np.array([3,2]),np.ones(2),h,a,a,h,fixed)
            self.assertEqual(ex.sum(),0. if closed else 5.)
            self.assertEqual(ex.sum(),im.sum())
if __name__=='__main__':unittest.main()
