"""Independent accelerated-correction audit. Right preconditioning cannot waive a residual."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from krylov import GMRES, build
from finite import solve
from test_upwind import case


class TestKrylov(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.here=TemporaryDirectory()
        so=Path(cls.here.name)/'trial.so'
        build(so)
        cls.gm=GMRES(so)

    @classmethod
    def tearDownClass(cls):
        cls.here.cleanup()

    def test_arbitrary_graph(self):
        rng=np.random.default_rng(4981)
        for n in (1,4,17,131,378):
            i,j=np.triu_indices(n,1)
            take=rng.random(len(i))<8/n
            i=i[take];j=j[take]
            order=rng.permutation(len(i))
            i=i[order];j=j[order]
            for _ in range(4):
                u,v=[10**rng.uniform(-5,3,len(i)) for _ in range(2)]
                a=10**rng.uniform(-1,3,n)
                J=np.diag(a)
                np.add.at(J,(i,i),u)
                np.add.at(J,(j,j),v)
                J[i,j]=-v
                J[j,i]=-u
                r=rng.normal(size=n)
                z=self.gm(i,j,u,v,a,r)
                self.assertLess(np.linalg.norm(J@z-r)/np.linalg.norm(r),1.01e-6)

    def test_ramp(self):
        rng=np.random.default_rng(146)
        n=120
        for _ in range(12):
            c=case(rng.normal(size=n),10**rng.uniform(-3,2,n),rng.uniform(0.,1.2,n),rng.uniform(.5,2.,n))
            c['pot']=rng.normal(size=n)
            for key in ['mob','sed']:c[key][::7]=0.
            x,y,_=solve(c,dt=77.,footprint='full')
            a,b,_=solve(c,dt=77.,footprint='full',linear=self.gm)
            np.testing.assert_allclose(x,a,atol=1.e-8,rtol=0.)
            np.testing.assert_allclose(y,b,atol=1.e-8,rtol=0.)
