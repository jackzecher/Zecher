import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from itertools import product
import numpy as np
from wedge import Solver,BASE,verify
solver=Solver(Path(sys.argv.pop(1)))

def square(L=20.,slope=.65):
    xy=L*np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    tri=np.array([[0,1,2],[0,2,3]],'i4')
    return NS(xy=xy,tri=tri,z=-slope*xy[:,0],deficit=np.zeros(4),
              wet=np.zeros(4,bool),stock=np.ones(4),forest=np.zeros(4))

class Tests(unittest.TestCase):
    def test_all_assignments(self):
        rng=np.random.default_rng(4201)
        for n in range(2,10):
            mask=np.array(list(product([False,True],repeat=n)))
            for _ in range(25):
                i,j=np.nonzero(np.triu(rng.random((n,n))<.45,1))
                unary=rng.integers(-8,10,n)*.25
                weight=rng.integers(0,12,len(i))*.25
                score=mask@unary-(mask[:,i]!=mask[:,j])@weight
                expected=mask[score==score.max()].all(0)
                val,m=solver.binary(unary,np.c_[i,j],weight)
                self.assertEqual(val,score.max())
                np.testing.assert_array_equal(m,expected)

    def test_slab(self):
        m=square()
        p=BASE
        phi=p['angle']
        cs=1/np.hypot(1.,.65)
        base=20**2*(15.7*.65*cs-(15.7-9.80665)*cs*np.tan(phi)-.9/cs)
        side=80*(.9+.5*(1-np.sin(phi))*(15.7-9.80665)*cs**2*np.tan(phi))
        for n in (1,2,4,8):
            x,a=solver.solve(m,n)
            self.assertEqual(len(x),2*n*n)
            self.assertEqual(a['groups'],1)
            self.assertAlmostEqual(a['optimal'],base-side,8)
            self.assertEqual(a['volume'],400.)
            self.assertAlmostEqual(verify(m,n,x,p)['volume_m3'],400.,9)
            self.assertEqual(solver.solve(m,n,water=0.)[1]['volume'],0.)
            m.deficit[:]=1.
            self.assertEqual(solver.solve(m,n)[1]['volume'],0.)
            m.deficit[:]=0.

    def test_stability(self):
        for m,kwargs in [(square(slope=0.),{}),(square(),dict(weight=0.,water=0.)),
                     (square(),dict(depth=2.)),(square(L=.5),{}),(square(),dict(cohesion=50.))]:
            self.assertEqual(solver.solve(m,**kwargs)[1]['volume'],0.)
        m=square()
        m.wet[1]=True
        self.assertEqual(solver.solve(m,n=1)[1]['volume'],200.)
        m.stock[:]=0.
        self.assertEqual(solver.solve(m)[1]['volume'],0.)

    def test_roots(self):
        m=square(L=3.)
        self.assertGreater(solver.solve(m)[1]['volume'],0.)
        m.forest[:]=1.
        self.assertEqual(solver.solve(m)[1]['volume'],0.)
        self.assertGreater(solver.solve(m,roots=0.)[1]['volume'],0.)

    def test_order(self):
        m=square()
        m.z[1]+=4.
        m.deficit[0]=.7
        for depth in (.6,1.):
            m.stock[3]=depth
            r,a=solver.solve(m,n=8)
            if depth<1.:
                self.assertEqual(a['positive'],87.5)
                self.assertEqual(a['selected'],0.)
            else:
                self.assertGreater(a['selected'],0.)
                self.assertGreater(a['internal'],0.)
            z=NS(**vars(m))
            z.tri=np.roll(m.tri[::-1],1,axis=1)
            z.xy=m.xy+382.
            z.z=m.z+100.
            s,b=solver.solve(z,n=8)
            for k in ('volume','optimal','groups','drive','margins','internal'):
                self.assertAlmostEqual(a[k],b[k],7)
            verify(z,8,s,BASE)

if __name__=='__main__':unittest.main()
