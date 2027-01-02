import unittest
from types import SimpleNamespace as NS
import numpy as np
from water import Water, connections, divide, area, fan, audit, G, settling


def mesh(x, t, closed=False):
    x = np.array(x, float)
    t = np.array(t, 'i4')
    conn = connections(t)
    if closed:
        conn = conn[conn[:,1] >= 0]
    return NS(x=x,tri=t,conn=conn)


def disk(radius=2.):
    t = np.arange(8)*np.pi/4.
    x = np.r_[[[0.,0.,0.]],np.c_[radius*np.cos(t), radius*np.sin(t), np.zeros(8)]]
    return mesh(x, [[0,i,1+i%8] for i in range(1,9)])


def independent(edge, drag, H, L):
    """Integrate point velocity, force and work using polynomial quadrature."""
    nodes, weights = np.polynomial.legendre.leggauss(8)
    z0, z1 = np.sort(edge[:,2])
    width = np.linalg.norm(edge[0,:2]-edge[1,:2])
    low = max(H-z1,0.)
    high = H-z0
    step = width/(z1-z0)
    R = (high+low)/3.
    loss = drag/R**(4./3.)
    result = np.zeros(5)
    cuts = sorted(set([low,high]+[x for x in [3.*(H-L)] if low<x<high]))
    for i,j in zip(cuts,cuts[1:]):
        root = np.sqrt(i)+(.5+.5*nodes)*(np.sqrt(j)-np.sqrt(i))
        e = root**2
        weights_m = weights*step*root*(np.sqrt(j)-np.sqrt(i))
        along = (high-e)/(z1-z0)
        d = np.maximum(2.*e/3.,L-H+e)
        v = np.sqrt((e-d)/(.5/G+loss))
        result += np.array([d*v,.5*G*e*e,d*v*loss*v*v,d*v*v,d*v*along]) @ weights_m
    result[-1] /= result[0]
    return result


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = Water()

    def test_flat_and_level(self):
        x = np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        for z in [0.,450.]:
            x[:,2] = z
            c = self.w.geometry(x,[z+1.,z+.125])
            np.testing.assert_allclose(c[0],[.5,.5,.25,z+1.,1./6.,1./6.],atol=1.e-13)
            np.testing.assert_allclose(c[1,:3],[.0625,.5,.00390625],atol=1.e-13)

    def test_storage(self):
        rng = np.random.default_rng(14)
        for levels in ([0.,0.,.5],[0.,.5,.5],[0.,1.e-10,10.],[0.,.5,1.],
                       [.5,0.,1.],[.5,1.,0.],[0.,0.,0.],rng.random(3)):
            x = np.c_[[1.,12.,2.],[2.,0.,14.],levels]
            tri = np.array([[0,1,2]])
            h = np.linspace(min(levels)+1.e-7,max(levels)+.75,101)
            curve = self.w.geometry(x,h)
            np.testing.assert_allclose(curve[:,3],h,rtol=0.,atol=1.e-12)
            x1,t1 = divide(x,tri)
            np.testing.assert_allclose(area(x1,t1).sum(),area(x,tri).sum(),rtol=1.e-14)
            parts = sum(self.w.geometry(x1[j],h) for j in t1)
            np.testing.assert_allclose(curve[:,[0,1,2,4,5]],parts[:,[0,1,2,4,5]],
                                       rtol=2.e-12,atol=1.e-11)

    def test_flux(self):
        x = np.array([[1.,0.,.125],[4.,3.,2.125]])
        for drag in [0.,.01,.5]:
            for H,L in [(.7,-1.),(1.2,1.),(3.,2.91),(2.7,1.),(3.,2.4)]:
                analytic = self.w.face(x,drag,[[H,L]])[0]
                target = independent(x,drag,H,L)
                np.testing.assert_allclose(analytic[[0,3,4,5,6]],target,rtol=1.e-12)
                eps = 1.e-6
                pairs = [[H+eps,L],[H-eps,L],[H,L-eps],[H,L+eps]]
                q = self.w.face(x,drag,pairs)[:,0]
                diff = (q[::2]-q[1::2])/(2.*eps)
                np.testing.assert_allclose(analytic[1:3],diff,rtol=1.e-7,atol=1.e-8)

    def test_critical(self):
        x = [[0.,0.,.125],[1.,0.,.125]]
        h = .3
        q,dh,dl,p,loss,mom,alpha = self.w.face(x,0.,[[.125+h,0.]])[0]
        self.assertAlmostEqual(q,np.sqrt(G*(2.*h/3.)**3))
        self.assertAlmostEqual(mom,G*(2.*h/3.)**2)
        self.assertAlmostEqual(.5*G*h*h,p)
        self.assertLess(mom,p)
        self.assertEqual(dl+loss,0.)
        self.assertEqual(alpha,.5)

    def test_bounds(self):
        rng = np.random.default_rng(112)
        x = np.array([[0.,0.,0.],[0.,3.,2.]])
        H = np.exp(rng.uniform(-10.,5.,size=5000))
        L = H*rng.random(len(H))
        p = self.w.face(x,.01,np.c_[H,L])
        f = self.w.face(x,0.,np.c_[H,L])
        self.assertTrue((p[:,0] < f[:,0]).all())
        self.assertTrue((p[:,:6] >= -1.e-14).all())
        self.assertTrue((p[:,3] > p[:,5]).all())
        self.assertTrue((p[:,4] <= (H-L)*p[:,0]).all())

    def test_still(self):
        m = mesh([[0,0,0],[1,0,.75],[1,1,.25],[0,1,1.5]],[[0,1,2],[0,2,3]],True)
        init = np.zeros((2,8))
        for j,tri in enumerate(m.tri):
            v,_,_,_,_,_ = self.w.geometry(m.x[tri],[.5])[0]
            init[j,0] = v
        r = self.w.interval(m, init,[0.,0.],.5,60.)
        np.testing.assert_allclose(r.state[:,0],init[:,0],atol=1.e-14,rtol=0.)
        np.testing.assert_allclose(r.state[:,5],.5,atol=1.e-14,rtol=0.)

    def test_dry_and_sill(self):
        m = mesh([[0,0,1],[1,0,0],[1,1,1],[0,1,.25]],[[0,1,2],[0,2,3]],True)
        init = np.zeros((2,8))
        r = self.w.interval(m,init,[0.,0.],.5,20.)
        np.testing.assert_array_equal(r.state[:,:5],0.)
        # V(1) = 1/6 m3 in first cell.
        r = self.w.interval(m,init,[.001,0.],.5,100.)
        self.assertEqual(r.state[1,0],0.)
        r2 = self.w.interval(m,r.state,[.001,0.],.5,100.)
        self.assertGreater(r2.state[1,0],0.)
        np.testing.assert_allclose(r2.state[:,0].sum(),.2,atol=1.e-14)
        self.assertGreaterEqual(r2.state[0,5],r2.state[1,5])

    def test_side(self):
        m = mesh([[0,0,1],[4,0,1],[0,2,0]],[[0,1,2]])
        init = np.zeros((1,8))
        a = self.w.interval(m,init,[.001],.5,60.)
        # The elevated edge cannot transmit this discharge.
        self.assertEqual(a.edge[0,0],0.)
        self.assertGreater(a.edge[1:,0].min(),0.)
        audit(m,init,a)
        b = self.w.interval(m,a.state,[0.],.5,60.)
        audit(m,a.state,b)
        self.assertLess(b.state[0,0],a.state[0,0])

    def test_settling_only(self):
        m = mesh([[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]],True)
        init = np.zeros((1,8))
        init[0,:3] = [.5,.01,.003]
        a = self.w.interval(m,init,[0.],.5,60.)
        analytic = init[0,1:3]*np.exp(-settling()*60.)
        np.testing.assert_allclose(a.state[0,1:3],analytic,rtol=1.e-13)
        np.testing.assert_allclose(a.state[0,1:3]+a.state[0,3:5],init[0,1:3],rtol=1.e-13)

    def test_split_and_rotation(self):
        m = disk()
        q = fan(m.x,m.tri,0)*.01
        init = np.zeros((8,8))
        r = self.w.interval(m,init,q,.5,30.)
        expected = audit(m,init,r)
        m.x[:, :2] = m.x[:, :2]@np.array([[.6,-.8],[.8,.6]])
        m.x[:, 2] += 700.
        shifted = self.w.interval(m,init,q,.5,30.)
        np.testing.assert_allclose(shifted.state[:,:5],r.state[:,:5],rtol=1.e-7,atol=1.e-11)
        m.x[:,2] = 0.
        flipped = self.w.interval(m,init,q,.5,30.,reverse=True)
        audit(m,init,flipped)
        self.assertGreater(expected['exit'][0],0.)
        self.assertLess(abs(flipped.edge[m.conn[:,1]<0,0].sum()-expected['exit'][0]),.01)

    def test_order_and_floor(self):
        m = disk()
        init = np.zeros((8,8))
        m.conn = m.conn[m.conn[:,1]>=0]
        q = np.arange(1.,9.)*.001
        for reverse in [True, False]:
            prev = init
            for forcing in (q, np.zeros(8)):
                r = self.w.interval(m,prev,forcing,.5,120.,reverse=reverse)
                a = audit(m,prev,r)
                print('closed control', reverse, a['max_cell_error'], a['residual'])
                self.assertTrue(np.all(a['max_cell_error']<1.e-13))
                self.assertTrue(np.all(abs(a['residual'])<1.e-13))
                prev = r.state

if __name__ == '__main__':
    unittest.main()
