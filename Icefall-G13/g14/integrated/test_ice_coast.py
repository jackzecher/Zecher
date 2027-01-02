import unittest
import numpy as np
from types import SimpleNamespace as NS
from ice_coast import distribution,geometry,drowned,regions,observe,survey

class Checks(unittest.TestCase):
    def setUp(self):
        self.b=NS(xy=np.stack([np.arange(7)*100.,np.zeros(7)],axis=1),
                  l_ocean=np.array([1,1,0,0,0,0,0],dtype='u1'),area=np.ones(7)*100.,
                  l_H=np.array([0.,0.,6.,0.,4.,5.,8.]),f_peakice=np.arange(7.),
                  f_glac=np.arange(7.),f_bed=np.array([-50.,-5.,0.,2.,0.,3.,4.]),
                  f_sed=np.array([0.,0.,3.,0.,6.,0.,0.]),
                  p=np.array([0,1,3,5,7,9,11,12]),nb=np.array([1,0,2,1,3,2,4,3,5,4,6,5]),
                  sha='',meta=dict(step=1,time=0,pitch=100.,survey_sea=0.,step_sea=0.))
        self.g=geometry(self.b)
    def test_quantile(self):
        x=distribution(np.array([2.,0.,8.]),np.array([6.,3.,1.]))
        np.testing.assert_array_equal(x,[2.,2.,8.,8.])
        self.assertIsNone(distribution([],[]))
    def test_contact(self):
        np.testing.assert_array_equal(self.g.dist,[200,100,100,200,300,400,500])
        m=regions(self.g)
        self.assertEqual(observe(self.b,m['first200'])['vertices'],2)
        res=survey(self.b,self.g,self.g,np.arange(7))
        self.assertEqual(res['neighbors_icy'],1)
        self.assertEqual(res['nearest_ice_m'],100.)
        self.assertAlmostEqual(res['ice_km2'],.0002)
    def test_inland_hole(self):
        r=drowned(self.b,self.g)
        self.assertEqual(r['below']['n'],2)
        self.assertEqual(r['connected']['n'],1)
        np.testing.assert_array_equal(r['connected']['rock_depth_m'],np.full(4,3.))
    def test_moving_shore(self):
        self.b.l_ocean[2]=1
        past=geometry(self.b)
        r=survey(self.b,past,self.g,np.arange(7))
        self.assertEqual(r['neighbors_icy'],0)
        self.assertEqual(r['dated']['first200']['ice']['over_km2'],0.)
        self.assertGreater(r['today']['first200']['ice']['over_km2'],0.)

if __name__=='__main__':unittest.main()
