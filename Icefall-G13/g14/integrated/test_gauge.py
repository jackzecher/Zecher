"""Geometry and discharge controls independent of the browser and the weather draw."""
import unittest
from types import SimpleNamespace as NS
import numpy as np
import gauge
from hydrograph import encode,decode,geometry,levels,polygon

class Gauges(unittest.TestCase):
    def test_codes(self):
        codes=np.arange(65536,dtype=np.uint16)
        physical=decode(codes)
        self.assertTrue((np.diff(physical)>0).all())
        np.testing.assert_array_equal(encode(physical),codes)
        x=np.r_[0.,np.geomspace(1.e-25,4095.,20000)]
        for cutoff in (.008,.03,.3):
            x=np.r_[x,np.nextafter(cutoff,0.),cutoff,np.nextafter(cutoff,np.inf)]
        est=decode(encode(x))
        np.testing.assert_array_equal(gauge.freq(x),gauge.freq(est))
        np.testing.assert_array_equal(x==0,est==0)
        self.assertLess(np.max(abs(est[x>=.008]/x[x>=.008]-1.)),.0003)
        for v in [np.nan,np.inf,-.1,4096.]:
            with self.assertRaises(ValueError):encode(np.array([v]))

    def test_known_volumes(self):
        # Independent planar triangle fan integration, including full/empty,
        # several tied vertices, and arbitrarily thin slivers.
        rng=np.random.default_rng(1969)
        d=np.r_[np.array([[1.,1.,1.],[1.,0.,0.],[1.,1.,0.],[1.e-4,-9.,50.]]),
                rng.uniform(-10,20,size=(521,3))]
        d[:,2]=np.maximum(.1,d[:,2])
        m=len(d)
        xy=np.broadcast_to(np.array([[0.,0.],[2.,0.],[0.,1.]]),(m,3,2))
        area=np.ones(m)
        wet,cap=geometry(d,area)
        low=100.-d.max(axis=1)
        a=NS(cap=cap,level=np.full(m,100.),lowest=low,area=wet)
        t=NS(d=d,area=area,ptr=np.arange(m+1),pt=xy,group=np.arange(m),faces=xy)
        targets=np.array([0.,.05,.5,.95,1.])[:,None]*d.max(axis=1)
        vol=np.array([[polygon(p,h-r)[1] for p,h,r in zip(xy,d,dd)] for dd in targets])
        vol[0]+=500.
        stage,check=levels(a,t,vol)
        np.testing.assert_allclose(stage,100.-targets,atol=1.e-5,rtol=0)
        self.assertLess(check['inverse_m3'],1.e-9)
        self.assertLess(check['polygon_m3'],1.e-9)
        with self.assertRaises(ValueError):levels(a,t,-vol)

    def test_local_residual(self):
        row=dict(original=[0.]*19,clipped=[0.]*3,checks=[0.]*6,basin=[[0.]*4 for _ in range(4)],pool=0.)
        self.assertEqual(gauge.audit_logs([row])['signed_sum_m3'],0.)
        row['clipped'][2]=.01
        with self.assertRaises(ArithmeticError):gauge.audit_logs([row])
        row['clipped'][2]=0.
        row['basin'][2][0]=.01
        with self.assertRaises(ArithmeticError):gauge.audit_logs([row])

if __name__=='__main__':unittest.main()
