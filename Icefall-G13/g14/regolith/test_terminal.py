"""Small mechanical checks for the observation path. Use the private build."""
import sys
from pathlib import Path
import ctypes as ct
from types import SimpleNamespace
import unittest
import numpy as np
from audit import singleton
from terminal import call, mass


def pair(n=2):
    # The central node links to one or two lower vertices. Unequal areas
    # exercise volume conversion. A 1 m run keeps the arithmetic transparent.
    assert n in (2,3)
    return SimpleNamespace(N=n,p=np.r_[0,np.arange(n-1,2*n-1)].astype('i4'),
        nb=np.r_[np.arange(1,n),np.zeros(n-1,dtype='i4')].astype('i4'),
        L=np.ones(2*(n-1)),fw=np.ones(2*(n-1)),
        area=np.array([4.,2.,1.])[:n],observer=observer,form=form)


class Checks(unittest.TestCase):
    def same(self,m,key,data):
        a,b,_,_ = call(m,key,data)
        z,h,obs,meta = call(m,key,data,True)
        np.testing.assert_array_equal(a,z)
        np.testing.assert_array_equal(b,h)
        stock = obs['made'] if key=='creep' else data['sed']
        budget = mass(m,data['bed'],z,stock,h)
        self.assertLess(budget['relative'],1.e-12)
        self.assertLess(budget['rock_interface_error_m'],1.e-12)
        self.assertLessEqual(budget['potential_change_m4'],0.)
        return z,h,obs

    def test_pair(self):
        m = pair()
        data = dict(bed=np.array([1.68,0.]),sed=np.array([.2,0.]),root=np.zeros(2))
        z,h,obs = self.same(m,'repose',data)
        np.testing.assert_allclose(h,[0.,.4])
        np.testing.assert_array_equal(obs['exhausted'],[1.,0.])
        np.testing.assert_allclose(obs['sent'],[.8,0.])
        np.testing.assert_allclose(obs['got'],[0.,.8])

    def test_violation(self):
        m = pair(3)
        data = dict(bed=np.array([1.68,0.,.1]),sed=np.array([1.2,0.,0.]),root=np.zeros(3))
        z,h,obs = self.same(m,'repose',data)
        self.assertEqual(obs['multi'][0],1)
        self.assertGreater(obs['times'][0],1)
        self.assertGreater(h[1],0.)
        self.assertGreater(h[2],0.)

    def test_skip(self):
        m = pair()
        data = dict(bed=np.array([1.68,0.]),sed=np.array([.2,0.]),skip=np.array([1,0],'u1'),
                    prod=np.ones(2)*.0001,Dc=np.ones(2),Sc=.95,dt=10.,sub=1)
        z,h,obs = self.same(m,'creep',data)
        np.testing.assert_array_equal(h,obs['made'])
        np.testing.assert_array_equal(z,data['bed'])
        self.assertEqual(h[0],.2)
        self.assertAlmostEqual(h[1],.45*np.log1p(.001/.45))

    def test_limited(self):
        m = pair()
        data = dict(bed=np.array([1.68,0.]),sed=np.array([.2,0.]),skip=np.zeros(2,'u1'),
                    prod=np.zeros(2),Dc=np.ones(2),Sc=.95,dt=10.,sub=2)
        z,h,obs = self.same(m,'creep',data)
        np.testing.assert_allclose(h,[.05,.3])
        np.testing.assert_allclose(obs['sent'],[.6,0.])
        np.testing.assert_array_equal(obs['limited'],[2.,0.])

    def test_ring(self):
        nodes = np.arange(5)
        l = np.zeros(4,'i4')
        r = np.arange(1,5)
        high,low,x,y = singleton(nodes,np.array([4,1,1,1,1]),l,r,np.array([.9,.4,.3,.2,.1]))
        np.testing.assert_array_equal(high,[1,0,0,0,0])
        self.assertFalse(low.any())
        high,low,x,y = singleton(nodes,np.array([5,1,1,1,1]),l,r,np.array([.9,.4,.3,.2,.1]))
        self.assertFalse(high.any())


if __name__=='__main__':
    work = Path(sys.argv.pop(1)).resolve()
    sys.path.insert(0,str(work/'build/engine'))
    import form
    observer = ct.CDLL(str(work/'build/observer.so'))
    observer.repose.restype = ct.c_double
    unittest.main()

