"""Compare B2 to a linear program built over full outlet paths."""
import unittest
import numpy as np
from scipy.optimize import linprog
from head import minimum,permit,paths,solve,RHO,K

def case(b,H,r=None,stage=None,liquid=None,load=None):
    n=len(b)
    if r is None:r=np.maximum(0,np.arange(n)-1)
    if stage is None:stage=b
    if liquid is None:liquid=np.full(n,100.)
    if load is None:load=np.zeros(n)
    return (np.arange(1,n),np.array(r),np.arange(n)>0,np.array(b,float),
           np.array(H,float),np.array(stage,float),np.array(liquid,float),np.array(load,float))

def lp(inputs,start,y,alpha):
    order,r,live,b,h,stage,w,f=inputs
    n=len(b)
    bounds=[(0.,RHO*h[i]) if live[i] else (max(0.,stage[i]-b[i]),)*2 for i in range(n)]
    obj=np.zeros(n);obj[start]=1
    m=[];c=[]
    i=start
    while live[i]:
        j=r[i]
        if w[i]<=0:return np.nan
        u=np.zeros(n);u[j]=1;u[i]=-1
        fall=b[i]-y[i]-(b[j]-y[j])
        m.extend([u,u*alpha]);c.extend([fall,fall-(0. if fall>=0 else 1.65*f[i]*(-fall)/w[i])])
        i=j
    res=linprog(obj,A_ub=m,b_ub=c,bounds=bounds,method='highs')
    if res.status==2:return np.nan
    if not res.success:raise ArithmeticError(res.message)
    return res.fun

class TestHead(unittest.TestCase):
    def test_thickness_dip(self):
        data=case([0,30,35],[0,60,10])
        self.assertTrue(35+9.17<30+RHO*60)
        np.testing.assert_allclose(minimum(*data,np.zeros(3),1.)[1:],[0,0])
    def test_reversal(self):
        args=case([0,25,10,30],[0,10,10,30])
        a=minimum(*args,np.zeros(4),1.)
        self.assertEqual(a[1],0.)
        self.assertTrue(np.isnan(a[2:]).all())
    def test_terminal(self):
        data=case([-4,-6],[0,10],stage=[0,0],liquid=[0,100],load=[0,10])
        self.assertAlmostEqual(minimum(*data,np.zeros(2),1.)[1],6.33)
        self.assertAlmostEqual(minimum(*data,np.zeros(2),.6)[1],4+2.33/.6)
    def test_flotation(self):
        for s in (0.,10000.,-175.):
            args=case([9.17+s,s],[0,10])
            self.assertAlmostEqual(minimum(*args,np.zeros(2),1.)[1],9.17)
            self.assertLess(abs(permit(*args,np.array([0.,3.]),1.)[1]),1.e-9)
    def test_zero(self):
        args=case([0,1,2],[0,30,30],liquid=[0,0,5])
        np.testing.assert_equal(permit(*args,np.array([0.,1.,1.]),1.),np.zeros(3))
    def test_confluence(self):
        a=case([7,0,14,18],[0,10,20,25],r=[0,0,1,1],liquid=[0,20,10,10],load=[0,4,2,2])
        p=minimum(*a,np.zeros(4),1.)
        self.assertTrue(np.isnan(p[1:]).all())
        self.assertTrue(np.all(permit(*a,np.array([0.,0,2,2]),1.)==0))
    def test_fixed_too_severe(self):
        b,h=[0,20,30],[0,50,11]
        o,r,l,b,h,s,w,f=case(b,h)
        args=(np.arange(3),r,l,b,h,s,w,np.ones(3),np.array([0.,0.,1.]),.1)
        y,a=solve(*args,'original')
        self.assertEqual(a['free_hydraulic_post'],0.)
        self.assertAlmostEqual(a['hydraulic_post'][0],.9)
        self.assertAlmostEqual(solve(*args,'air')[0][2],1.)
    def test_random_linear_programs(self):
        rg=np.random.default_rng(92131)
        for _ in range(25):
            n=10;r=rg.integers(0,np.maximum(1,np.arange(n)))
            b=rg.normal(0,13,n)
            h=rg.uniform(6,70,n);h[0]=0
            load=rg.uniform(0,12,n);load[0]=0.
            q=rg.uniform(2,60,n)
            f=paths(np.arange(1,n),r,np.arange(n)>0,load)
            a=case(b,h,r=r,liquid=q,load=f,stage=b+rg.uniform(0,12,n))
            for alpha in (1.,K['air']/RHO,K['pure']/RHO):
                y=permit(*a,load,alpha)
                q0=minimum(*a,np.zeros(n),alpha)
                p=minimum(*a,y,alpha)
                self.assertTrue(np.isfinite(p[y>0]).all() and np.isfinite(q0[y>0]).all())
                self.assertTrue(np.all((y>=0)&(y<=load)))
                truth=[lp(a,i,y,alpha) for i in range(1,n)]
                np.testing.assert_allclose(p[1:],truth,atol=1.e-8,equal_nan=True)
