"""Independent invariants, failure controls and analytic convergence tests."""
import unittest
import numpy as np
from flume import evolve,G

class Checks(unittest.TestCase):
    def setUp(self):
        self.z=np.zeros((8,30));self.a=np.zeros((8,30,3))
        self.rng=np.random.default_rng(20270101)

    def test_dry(self):
        w,r,_=evolve(self.rng.normal(size=self.z.shape),self.a,.1,2.)
        self.assertTrue((w==0).all())
        self.assertEqual(r['correction'],0.)

    def test_resting_islands(self):
        y,x=np.indices((38,46))
        bed=.3*np.cos(x*.32)+.2*np.sin(y*.24)+.11*self.rng.normal(size=x.shape)
        a=np.zeros(x.shape+(3,));a[:,:,0]=np.maximum(0.,.06-bed)
        w,r,_=evolve(bed,a,.1,3.)
        self.assertLess(abs(w-a).max(),1.e-12)
        self.assertEqual(r['correction'],0.)

    def test_periodic_translation(self):
        self.a[:]=[.13,.087,-.028]
        w,r,_=evolve(self.z,self.a,.1,1.,(2,2,2,2))
        np.testing.assert_allclose(w,self.a,rtol=1.e-14)
        self.assertAlmostEqual(r['middle'],.087*.8,13)

    def test_rotation(self):
        z=self.rng.uniform(size=self.z.shape)*.045
        a=self.a.copy();a[:,:,0]=self.rng.uniform(.01,.1,z.shape)
        a[:,:,1:]=self.rng.uniform(-.01,.01,a[:,:,1:].shape)
        w,r,_=evolve(z,a,.1,.7,rough=.037)
        v,_,_=evolve(z.T,a.transpose(1,0,2)[:,:,[0,2,1]],.1,.7,rough=.037)
        np.testing.assert_allclose(w,v.transpose(1,0,2)[:,:,[0,2,1]],rtol=0,atol=1.e-12)
        b=a[:,::-1].copy();b[:,:,1]*=-1
        u,_,_=evolve(z[:,::-1],b,.1,.7,rough=.037)
        u[:,:,1]*=-1
        np.testing.assert_allclose(w,u[:,::-1],rtol=0,atol=1.e-12)
        self.assertLess(abs(r['residual']),1.e-12)

    def test_uniform_friction(self):
        h=.108; q=.16; rough=.043; t=2.
        self.a[:,:,0]=h;self.a[:,:,1]=q
        a,r,_=evolve(self.z,self.a,.1,t,(2,2,2,2),rough=rough)
        exact=q/(1+G*rough**2*q*t/h**(7/3))
        np.testing.assert_allclose(a[:,:,1],exact,rtol=2.e-13)

    def test_feed(self):
        self.a[:]=[.13,.11,0.]
        w,r,out=evolve(self.z,self.a,.1,2.,(3,1,0,0),self.a[:,0])
        self.assertAlmostEqual(r['inflow'],.11*.8*2,12)
        self.assertAlmostEqual(r['east'],out.sum(),12)
        self.assertAlmostEqual(r['inflow'],r['east'],12)
        self.assertLess(abs(w-self.a).max(),1.e-13)

    def test_blocked_and_diverted(self):
        z=self.z.copy();z[:,15:]=1.6
        u=np.zeros((len(z),3));u[2:6]=[.14,.08,0.]
        for k in [0,1]:
            w,r,_=evolve(z,self.a,.1,2.,(3,1,k,0),u,.035)
            self.assertEqual(r['east'],0)
            self.assertEqual(float(w[:,16:,0].max()),0.)
            if k:self.assertGreater(r['south'],0.)
            else:self.assertEqual(r['south'],0.)
            self.assertLess(abs(r['residual']),1.e-12)

    def test_ritter(self):
        # z=0, h=1 to the left, dry to the right. At t=1, c=sqrt(g),
        # h=(2c-x/t)^2/(9g) between the wave head and dry-front.
        errors=[]
        for nx in (160,320,640):
            dx=20./nx;x=(np.arange(nx)+.5)*dx-10
            z=np.zeros((2,nx));a=np.zeros((2,nx,3))
            a[:,:,0]=x<0
            w,r,_=evolve(z,a,dx,1.)
            c=np.sqrt(G)
            exact=np.clip((2*c-x)/(3*c),0.,1.)**2
            hu=exact*np.where(x>-c,2./3*(c+x),0.)
            errors.append(np.mean(abs(w[0,:,0]-exact)+abs(w[0,:,1]-hu)/c))
            self.assertEqual(r['correction'],0.)
        print('Ritter mean depth + scaled flux errors',errors,flush=True)
        self.assertTrue(errors[2]<errors[1]<errors[0])
        self.assertLess(errors[-1],.02)

    def test_protect(self):
        for bad in [dict(cfl=.8),dict(rough=-1.),dict(bc=(2,1,0,0)),dict(bc=(3,1,0,0))]:
            with self.assertRaises(ValueError):evolve(self.z,self.a,.1,1.,**bad)
        self.a[:,:,1]=1.
        with self.assertRaises(ValueError):evolve(self.z,self.a,.1,1.)
        self.a[:,:,0]=1.
        with self.assertRaises(ArithmeticError):evolve(self.z,self.a,.1,1.,limit=1)

if __name__=='__main__':unittest.main(verbosity=2)
