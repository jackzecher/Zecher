import itertools,unittest
import numpy as np
from types import SimpleNamespace as NS
from scipy.optimize import root,brentq
from implicit import Network

def network(b,k=1.,fixed=None,ci=.1,a=1.,edges=None,**kw):
    n=len(b)
    if edges is None:edges=[(i,i+1) for i in range(n-1)]
    i,j=np.array(edges,dtype=np.int32).T
    pin=np.zeros(n,bool)
    if fixed is not None:pin[fixed]=True
    return Network(NS(i=i,j=j,g=365.*np.ones(len(i))*k,cap=np.array(b,float),decay=np.ones(n)*a,
                      fixed=pin,ci=np.ones(n)*ci*(~pin),order=np.arange(n),mouth=np.arange(n)),**kw)

def advance(net,start,s=0.,dt=1.,rev=False):
    v=np.array(start,float);r=np.zeros_like(v)
    gain=np.ones_like(v)*s
    d,q,_,_=net.integrate(dt,rev,v,gain,r)
    np.testing.assert_allclose(gain.sum(),d+q,atol=5.e-11)
    return v,r

def exhaustive(m,start):
    # Independent dense search over every subset of active seepage faces.
    def residual(x):
        h=m.cap+x*m.ci
        res=x-start
        for i,j,g in zip(m.i,m.j,m.g):
            if h[j]>h[i]:i,j=j,i
            if not m.fixed[i]:
                amount=g/365.*np.exp((h[i]-m.cap[i])/m.decay[i])*(h[i]-h[j])
                res[i]+=amount;res[j]-=amount
        return res
    for wet in itertools.product([True,False],repeat=len(start)):
        zero=np.array(wet)|m.fixed
        sol=root(lambda x: np.where(zero,x,residual(x)),np.minimum(start,0.),tol=1.e-11)
        x=sol.x;r=-residual(x)
        if (np.all(abs(x[zero])<1.e-8) and np.all(abs(r[~zero])<1.e-8)
            and max(x)<1.e-8 and min(r)>-1.e-8):return x,r
    raise ArithmeticError('independent root not found')

class TestImplicit(unittest.TestCase):
    def test_empty(self):
        v,r=advance(network([10,10,10]),[-1,-1,-1])
        np.testing.assert_equal(v,[-1,-1,-1]);np.testing.assert_equal(r,0.)
    def test_wet(self):
        v,r=advance(network([3,3,3]),[0]*3,1.)
        np.testing.assert_equal(v,0.);np.testing.assert_equal(r,1.)
    def test_steep_dry(self):
        v,r=advance(network([65,0],500.,fixed=[1]),[-20.,0.])
        y=brentq(lambda x:x+20+500*np.exp(x/10)*(65+x/10),-650,0)
        self.assertAlmostEqual(v[0],y,9);self.assertAlmostEqual(r[1],-y-20,9)
    def test_no_fixed_supply(self):
        v,r=advance(network([5,4],fixed=[0]),[0,-1])
        np.testing.assert_equal(v,[0,-1]);np.testing.assert_equal(r,0.)
    def test_transmit(self):
        v,r=advance(network([9,5,0],fixed=[2]),[0,0,0],[4,1,0])
        np.testing.assert_allclose(v,0.,atol=1e-10)
        np.testing.assert_allclose(r,[0,0,5],atol=1e-10)
    def test_direction_change(self):
        net=network([1,2])
        v,r=advance(net,[0,-15])
        self.assertLess(v[0],0.)
        w,d=advance(net,v,[0.,28.])
        self.assertGreater(w[0],v[0]);self.assertGreater(d[1],0.)
    def test_abort(self):
        with self.assertRaises(ArithmeticError):
            advance(network([180,3],limit=1),[0,-3])
    def test_dense(self):
        rng=np.random.default_rng(97011)
        for _ in range(20):
            b=rng.uniform(-12,12,4)
            k=rng.uniform(.1,5,5)
            edges=[(0,1),(0,2),(1,2),(1,3),(2,3)]
            n=network(b,k,edges=edges)
            y=rng.uniform(-7.,4.,4)
            truth=exhaustive(n.m,y)
            for net,rv in [(n,False),(n,True),(network(b+2142.,k,edges=edges),True)]:
                pred=advance(net,np.minimum(y,0.),np.maximum(y,0.),rev=rv)
                np.testing.assert_allclose(truth,pred,atol=1.e-8,rtol=1.e-8)
