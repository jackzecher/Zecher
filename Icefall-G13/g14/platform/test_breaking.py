import unittest
import math
import numpy as np
from breaking import Storm, Shelf, forward, fraction, q_alt, group, G, T


class Energy(unittest.TestCase):
    def test_root(self):
        for b in np.hstack((np.linspace(.002,1,1200),1-10.**np.arange(-15.,-2.))):
            q=fraction(b)
            self.assertTrue(0<q<=1.)
            self.assertLess(abs(q-q_alt(b)),1.e-12)
            observed=1. if q==1. else -math.expm1(math.log(q))/-math.log(q)
            self.assertLess(abs(observed-b),1.e-10)
        self.assertEqual(fraction(0.),0.)
        self.assertEqual(fraction(2.),1.)

    def test_dimensions(self):
        self.assertAlmostEqual(group(5000.,8.),G*8./(4.*math.pi),places=9)
        self.assertLess(abs(group(.001,15.)/math.sqrt(G*.001)-1.),1.e-4)
        self.assertAlmostEqual(Storm(2,7).flux()*4,Storm(4,7).flux(),places=10)

    def test_zero(self):
        self.assertEqual(forward(Storm(0.),2.,'saturated',.05,20,256),(0.,0.,0))
        self.assertEqual(Shelf(Storm(),3.,'surplus',20).sweep(0.,10,2),(0.,1.,0))

    def test_invalid(self):
        for y in [-1.,math.nan,math.inf]:
            with self.assertRaises(ValueError):fraction(y)
            with self.assertRaises(ValueError):Storm(y).flux()
            with self.assertRaises(ValueError):group(y,10.)
        with self.assertRaises(ValueError):Shelf(Storm(),2.,'none',300.)

    def test_deep(self):
        x,e,k=forward(Storm(.2),50.,'saturated',.015,20,256)
        self.assertAlmostEqual(e,1.,places=10)
        self.assertAlmostEqual(x,T*.015,places=7)

    def test_excess(self):
        r=Shelf(Storm(),2.1,'surplus',3750.)
        self.assertGreater(r.initial,0.)
        x=r.initial*.55
        e,t=r.at(x)
        self.assertAlmostEqual(e,1.-r.rate*x,places=12)
        self.assertAlmostEqual(e,math.exp(-r.rate*t),places=12)
        for w in ('saturated','surplus'):
            r=Shelf(Storm(),2.1,w,3750.)
            e,t=map(np.array,zip(*(r.at(d) for d in np.linspace(0.,3750.,101))))
            self.assertTrue(np.all(np.diff(e)<=0.) and np.all(np.diff(t)>0.))
            self.assertGreater(e.min(),0.)

    def test_travel(self):
        for w in ('saturated','surplus'):
            shelf=Shelf(Storm(),3.5,w,1250.)
            x,e,loss=shelf.reference(1250.)
            for d,n in ((20,16),(120,1),(40,64)):
                y,f,k=shelf.sweep(.05,d,n)
                self.assertLess(abs(x-y),1.e-3)
                self.assertLess(abs(f+shelf.loss+loss-1.),1.e-8)
