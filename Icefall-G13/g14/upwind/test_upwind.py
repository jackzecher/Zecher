"""Independent scalar and tiny network checks for direction-selection feedback."""
import os
from pathlib import Path
import unittest
import numpy as np
from scipy.optimize import root
from panel import Solver

def case(bed,mob,sed=None,A=None,edges=None):
    n=len(bed);v=np.arange(n)
    graph=np.zeros((n,n),dtype=bool)
    for i,j in (edges if edges is not None else zip(v,v[1:])):graph[i,j]=graph[j,i]=1
    a,b=np.where(graph)
    return dict(p=np.r_[0,np.cumsum(graph.sum(1))],nb=b,L=np.ones(len(b)),fw=np.ones(len(b)),
                area=np.ones(n) if A is None else np.asarray(A,float),mob=np.asarray(mob,float),pot=np.zeros(n),
                sed=np.full(n,50.) if sed is None else np.asarray(sed,float),bed=np.asarray(bed,float))


def reference(c,dt):
    n=len(c['bed'])
    opening=c['bed']+c['pot']
    def evaluate(y):
        diff=y[:,None]-y[None,:]
        flux=dt*c['mob'][:,None]*np.maximum(diff,0.)
        return (y-opening)*c['area']+flux.sum(1)-flux.sum(0)
    sol=root(evaluate,opening)
    if np.max(abs(evaluate(sol.x)))>1.e-8:raise RuntimeError('dense root')
    return sol.x


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solver=Solver(Path(os.environ.get('UPWIND_BUILD','runs/g14-upwind')))

    def test_two(self):
        for rev in (False,True):
            c=case([8.,2.],[2.,.1],A=[3,7])
            if rev:c['bed']=c['bed'][::-1]
            u=4*(.1 if rev else 2.)
            vol=6.*u/(1.+u*(1./3+1./7))
            if rev:vol=-vol
            expected=c['bed']+np.array([-vol/3,vol/7])
            z,_,y,_=self.solver(c,dt=4)
            np.testing.assert_allclose(z,expected,atol=1e-9)
            np.testing.assert_allclose(y,expected,atol=1e-9)

    def test_degenerate(self):
        for c in [case([2,2,2],[1,2,3]),case([10,4,1],[0,0,0]),case([10,4,1],[1,2,3],[0,0,0])]:
            z,s,_,_=self.solver(c,dt=1.)
            np.testing.assert_array_equal(z,c['bed'])
            np.testing.assert_array_equal(s,c['sed'])

    def test_cap(self):
        c=case([10,3],[15,1],[.02,5])
        z,s,y,r=self.solver(c,dt=3.)
        self.assertEqual(r['limited'],1)
        self.assertAlmostEqual(s[0],.00002)
        self.assertGreater(r['committed_residual_m'],1.)
        self.assertGreater(np.max(abs(z-y)),1.)

    def test_unilateral(self):
        c=case([10.,4.],[0.,10.])
        z,_,_,_=self.solver(c,dt=2.)
        np.testing.assert_array_equal(z,c['bed'])

    def test_plateau(self):
        # A flat pair draws from a third, high node. The sign cannot be
        # determined from the first two heights alone.
        outcomes=[]
        for lag in (False,True):
            records=[]
            for eps in (-1e-12,0.,1e-12):
                c=case([2.+eps,2,10],[.05,15.,4.])
                z,_,_,_=self.solver(c,dt=10.,lag=lag)
                records.append(z)
            outcomes.append(float(np.ptp(records,axis=0).max()))
        self.assertLess(outcomes[0],1e-8)
        self.assertGreater(outcomes[1],1.)

    def test_cliques(self):
        rng=np.random.default_rng(418)
        for size in (3,4,6,10):
            edges=list(zip(*np.triu_indices(size,1)))
            for trial in range(10):
                c=case(rng.uniform(-3.,3.,size),10**rng.uniform(-1.,2.,size),
                       A=rng.uniform(.5,2,size),edges=edges)
                c['pot']=rng.normal(0.,.5,size)
                ref=reference(c,6.)
                z,_,y,stats=self.solver(c,dt=6.)
                np.testing.assert_allclose(ref,y,atol=2e-8,rtol=0.)
                np.testing.assert_allclose(z+c['pot'],y,atol=2e-8,rtol=0.)
                self.assertEqual(stats['limited'],0)
                self.assertFalse(stats['energy_increase'])

    def test_order_and_datum(self):
        c=case([8,4,3,9,7],[4,.4,1,3,2])
        z,_,_,_=self.solver(c,dt=3.)
        for field in ('mob','bed','sed','area'):c[field]=c[field][::-1]
        c['bed']+=1000.
        reverse,_,_,_=self.solver(c,dt=3.)
        np.testing.assert_allclose(reverse[::-1]-1000.,z,atol=1e-8,rtol=0)

if __name__=='__main__':unittest.main()
