"""Physical controls on soil transfer, with no reference to terrain acceptance bands."""
import unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from lift import Solver,summarize,METRICS

def flat(edge=6.,fall=0.,stock=2.,boundary=False):
    xy=edge*np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    return NS(xy=xy,tri=np.array([[0,1,2],[0,2,3]]),z=-fall*xy[:,0],
              wet=np.array([False,boundary,False,False]),sed=np.full(4,stock))

def event(x=0.,y=0.,angle=0.,volume=3.,face=0):
    return np.array([[0.,0.,face,0.,x,y,angle,volume,0.,1.]])

def run(m,e,n=32,gravity=True):
    s,a=solver.run(m,e,n,gravity)
    summarize(e,s,a)
    return NS(**dict(zip(METRICS,s[0]))),a

class TestLift(unittest.TestCase):
    def test_flat_integral(self):
        m=flat()
        for x,y in [(0.,0.),(.34,-.471)]:
            errors=[]
            for n in (16,32,64,128):
                r,a=run(m,event(x,y),n)
                errors.append(abs(r.lifted-3.))
                self.assertAlmostEqual(r.deposited,r.lifted,places=9)
                self.assertEqual(r.exported,0.)
                self.assertLessEqual(r.violation,1.001e-8)
                self.assertGreater(r.dissipation,0.)
                self.assertGreater(r.east,0.)
                self.assertAlmostEqual(a[a[:,0]<0,8].mean(),(12./n)**2,places=10)
            print('flat volume errors',x,y,errors,flush=True)
            self.assertLess(errors[-1],.03)
            self.assertLess(errors[-1],errors[0])

    def test_plate_and_supply_controls(self):
        for m,e in [(flat(stock=0.),event()),(flat(),event(volume=-1.)),(flat(),event(volume=0.))]:
            r,a=run(m,e)
            self.assertEqual(r.lifted,0.)
            self.assertEqual(a.shape[0],0)
        s,a=solver.run(flat(),event()[:0])
        self.assertFalse(s.size or a.size)
        r,a=run(flat(stock=.05),event())
        self.assertGreater(r.unavailable,0.)
        self.assertAlmostEqual(r.cut,.05)
        self.assertTrue(np.all(a[:,7]+a[:,9]>=-1.e-12))

    def test_bearings(self):
        east,_=run(flat(),event(),gravity=False)
        west,_=run(flat(),event(angle=180.),gravity=False)
        self.assertAlmostEqual(east.east,-west.east,places=10)
        self.assertAlmostEqual(east.north,0.,places=10)
        self.assertAlmostEqual(east.path,0.)
        self.assertGreater(east.east,0.)

    def test_topology(self):
        r,a=run(flat(),event())
        alt,b=run(flat(),event(face=1))
        np.testing.assert_array_equal(a,b)
        self.assertEqual(r.path,alt.path)
        m=flat()
        m.tri=m.tri[::-1].copy()
        q,t=run(m,event(face=1))
        for k in ['lifted','deposited','exported','cut']:self.assertAlmostEqual(getattr(r,k),getattr(q,k))
        # The spatial order of equal-gradient transfers must not depend on face IDs.
        u=np.unique(a[:,[4,5,9]],axis=0)
        v=np.unique(t[:,[4,5,9]],axis=0)
        np.testing.assert_allclose(u,v,rtol=0.,atol=1.e-10)

    def test_permutation(self):
        m=flat()
        for az in [40.,225.,316.]:
            _,a=run(m,event(.05,0.,az),n=24)
            q=flat()
            q.tri=q.tri[::-1].copy()
            _,b=run(q,event(.05,0.,az,face=1),n=24)
            u=np.unique(a[:,[4,5,9]],axis=0)
            v=np.unique(b[:,[4,5,9]],axis=0)
            np.testing.assert_allclose(u,v,rtol=0.,atol=1.e-10)

    def test_receiving_limit(self):
        # Dry upstream half discharges against the contact with a wet face.
        m=flat(fall=1.2,boundary=True)
        r,a=run(m,event(-2.,2.,face=1))
        self.assertGreater(r.exported,0.)
        self.assertGreater(r.path,0.)
        self.assertGreater(r.dissipation,0.)
        self.assertAlmostEqual(r.deposited+r.exported,r.lifted,places=9)
        self.assertFalse((a[a[:,1]==0,9]!=0.).any())
        q,_=run(m,event(-.1,.1,face=1))
        self.assertGreater(q.boundary,0.)

if __name__=='__main__':
    solver=Solver(Path(sys.argv.pop(1)))
    unittest.main()
