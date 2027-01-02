"""Control the observation and bookkeeping independently of the field cases."""
from types import SimpleNamespace as NS
import unittest
import numpy as np
from continuation import account, identify, Destination
from terrain import Terrain
from windows import cut, component
from water import divide, fan


class Tests(unittest.TestCase):
    def test_interior_ridge(self):
        x = np.array([[0,0],[5,0],[5,1],[0,1],[5,3],[0,3],[0,-3],[5,-3]],float)
        z = 1.-.1*x[:,0]+np.array([0.,0.,1.,1.,-1.,-1.,2.,2.])
        t = [[0,1,2],[0,2,3],[3,2,4],[3,4,5],[6,7,1],[6,1,0]]
        with Terrain(x,z,t,[1,1,2,3,4,5,6,7],[1]*8) as tin:
            p = tin.profiles([0],[.5],np.array([[2.5]]),False)
            self.assertLess(p.end[0,0,1],p.pos[0,2])
            self.assertAlmostEqual(p.high[0,0,1],p.pos[0,2]+1.)
            self.assertGreater(p.breaks[0,0,1],0)

    def test_domain(self):
        raw = np.array([[0,1,2],[2,1,3],[3,4,5],[0,2,6]])
        np.testing.assert_array_equal(component(raw,0),[True,True,False,True])
        edges = np.array([[[2.,1.],[2.,-1.]],[[1.,1.],[1.,-1.]]])
        np.testing.assert_allclose(cut(np.zeros(2),np.array([3.,1.5]),edges),[1.,.5])
        self.assertIsNone(cut(np.zeros(2),np.array([.5,1.]),edges))

    def test_subdomain(self):
        p = np.array([[0,0,1],[1,0,2],[0,1,3],[-1,0,2],[0,-1,1],[2,2,.5]],float)
        t = np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,1],[2,1,5]])
        meshes = []
        for n in [4,5]:
            x,tri = divide(p,t[:n])
            meshes.append(NS(x=x,tri=tri,origin=np.zeros(3),fan=fan(x,tri,0)))
        np.testing.assert_array_equal(identify(*meshes),np.arange(20)<16)

    def test_annulus(self):
        # First edge is stored from the outer side inwards. Both directions
        # carry water and sediment and there is an open edge in each region.
        t = np.array([True,False])
        conn = np.array([[1,0,0,1],[0,-1,1,2],[1,-1,2,3]])
        q = np.array([10.,.1,.1])
        f = np.zeros((3,12))
        f[0,:3],f[0,3:6] = .2*q,.8*q
        f[1,:3],f[2,:3] = .1*q,.5*q
        z = np.zeros((2,8))
        state = z.copy()
        state[:,:3] = [.3*q,.1*q]
        state[:,2] -= [.01,.005]
        state[:,4] += [.01,.005]
        r = account(t,conn,f,z,state,q)
        for name in ('inner','outer'):
            np.testing.assert_allclose(r[name]['residual'],0.,atol=1.e-14)
        np.testing.assert_allclose(r['out'],.8*q)
        np.testing.assert_allclose(r['back'],.2*q)
        f[1,0] = .2
        with self.assertRaises(ArithmeticError):
            account(t,conn,f,z,state,q)

    def test_destination(self):
        x = np.array([[0.,0.],[1.,-1.],[1.,1.],[2.,0.]])
        tri = np.array([[0,1,2],[1,3,2]],'i4')
        z = np.array([4.,2.4,1.6,0.])
        rec = np.array([2,1,2,3])
        with Terrain(x,z,tri,rec,[1]*4) as t:
            o = NS(xy=x,tri=tri,rec=rec,next=t.walk().to,N=4,
                   ocean=np.array([False,True,True,True]),w=z)
            raw = NS(tri=tri[[0]],conn=np.array([[0,-1,0,1]]))
            # A route on the exposed edge need not reenter. Entering the
            # interior of the same triangle definitely does.
            self.assertEqual(Destination(o,t,raw,np.arange(4),False)(0),2)
            self.assertEqual(Destination(o,t,raw,np.arange(4),True)(0),-1)


if __name__ == '__main__':
    unittest.main()
