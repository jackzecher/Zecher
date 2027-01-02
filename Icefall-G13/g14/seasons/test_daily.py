from pathlib import Path
import unittest
import numpy as np
import daily
from model import weather

class Snow(unittest.TestCase):
    def test_integral(self):
        for t in [-4.,-2.,0.,2.,4.]:
            self.assertAlmostEqual(daily.thaw(t,3.)-daily.thaw(-t,3.),t)
        self.assertAlmostEqual(daily.thaw(0.,3.),3./np.pi)
    def test_thaw(self):
        s,b,r,e,f,h,_,m,j=daily.column(.01,10.,3.,1.,.02,.01,0.,0.,0.,0.)
        self.assertAlmostEqual(f,.04)
        self.assertAlmostEqual(j,.01)
        self.assertAlmostEqual(m,.02)
        self.assertEqual(s+b,0.)
        x=daily.column(.05,-10.,3.,1.,.02,.07,0.,0.,0.,0.)
        self.assertAlmostEqual(x[0],.07)
        self.assertEqual(x[4],0.)
    def test_root(self):
        d=daily.column(.3,12.,1.,1.,0.,0.,0.,.1,0.,.2)
        v=0.
        for _ in range(100):v=daily.column(.003,12.,1.,.01,0.,0.,v,.1,0.,.2)[2]
        self.assertAlmostEqual(d[2],v)
        self.assertAlmostEqual(sum(d[2:6]),.3)
        self.assertGreater(d[2],0.)
        a=daily.column(0.,0.,0.,1.,0.,0.,v,.1,.2,.9)
        self.assertAlmostEqual(a[3],v)
        self.assertEqual(a[4]+a[5],0.)

class Aquifer(unittest.TestCase):
    def run_column(self,n,offset=0,reverse=False):
        x=np.array([-1.,-1.,-1.])
        a=np.array([0,1]);b=a+1
        c=np.full(2,365.)
        k=np.array([2.,1.,.4])+offset
        y=np.zeros(3)
        for r in range(n):
            out=daily.aquifer(1./n,bool(r%2)^reverse,a,b,c,k,np.ones(3),np.ones(3),
                               np.zeros(3,np.bool_),x,np.zeros(3),y,np.arange(3))
            self.assertAlmostEqual(sum(out[:2]),0.,places=12)
        return x
    def test_no_reversal(self):
        v=np.array([0.,-5.]);y=np.zeros(2);c=np.ones(2)
        h=np.array([2.,1.]);bound=np.zeros(2,np.bool_)
        daily.pair(0,1,1.,1.e3,h,c,c,bound,v,y)
        np.testing.assert_allclose(h,[1.5,1.5])
        np.testing.assert_allclose(v,[-.5,-4.5])
        bound[1]=True
        self.assertEqual(daily.pair(1,0,1.,1.,h,c,c,bound,v,y),0.)
    def test_hydrostatic(self):
        c=np.ones(2);x=np.array([-.5,-1.]);y=np.zeros(2)
        flux=daily.aquifer(1.,False,np.array([0]),np.array([1]),c,np.array([.5,1.]),c,c,
                      np.zeros(2,np.bool_),x,np.zeros(2),y,np.arange(2))
        self.assertEqual(sum(flux),0.)
    def test_pulse(self):
        x=np.array([-.05,0.]);y=np.zeros(2);c=np.ones(2)
        flux=daily.aquifer(1.,False,np.array([0]),np.array([1]),365.*c,np.array([1.,0.]),
                      np.array([1.,0.]),c,np.array([False,True]),x,np.array([.25,0.]),y,np.arange(2))
        self.assertAlmostEqual(y[0],.20)
        self.assertAlmostEqual(y[1],1.-np.exp(-1.))
        self.assertAlmostEqual(flux[0]+flux[1],.25)
        self.assertAlmostEqual(flux[3],y[1])
    def test_refine(self):
        y=self.run_column(256)
        errors=[np.linalg.norm(y-self.run_column(n)) for n in [1,4,16,64]]
        self.assertTrue(np.all(np.diff(errors)<0))
        np.testing.assert_allclose(self.run_column(4),self.run_column(4,20))
        self.assertLess(np.linalg.norm(y-self.run_column(256,reverse=True)),1.e-5)

class Storage(unittest.TestCase):
    def test_storage(self):
        for x in [.01,4.,1.e6]:
            o=daily.spill(x,50.,2.,86400.)
            np.testing.assert_allclose(o,86400.*1.6*2.*((x-o)/50.)**1.5,rtol=1.e-8)
        self.assertEqual(daily.spill(-1.,50.,2.,86400.),0.)
    def test_terminals(self):
        a=np.arange(6);b=np.array([2,3,4,5,4,5]);c=a>=4
        rain=np.array([.5,.4,.3,.2,0.,0.])
        y=np.zeros(6);q=y.copy()
        vol=y.copy();vol[2]=2.;pond=y.copy()
        r=daily.route(a,b,c,rain,y,q,np.array([-1,-1,2,-1,-1,-1]),np.ones(6),
                      vol,np.ones(6),1.,y,pond,True)
        self.assertAlmostEqual(r[0],.8)
        self.assertAlmostEqual(r[2],.6)
        np.testing.assert_allclose(daily.accumulate(a,b,c,rain)[4:],[.8,.6])
    def test_occurrence(self):
        phi,p,k,b=weather.parameters()
        m=(weather.WET/weather.DAYS)[weather.MONTH]
        np.testing.assert_allclose(p+phi*np.roll(m,1),m)
        self.assertGreater(k,0.)
        np.testing.assert_allclose((k*b+1)*weather.WET,weather.MM)

if __name__=='__main__':unittest.main()
