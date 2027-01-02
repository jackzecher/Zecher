"""Check every vertex against bottleneck paths with no tree or topographic ordering."""
import unittest
import numpy as np
from scipy.sparse import csr_matrix
from summits import profile,measure

class Test(unittest.TestCase):
    def check(self,z,edges,land=None):
        z=np.asarray(z,dtype=float)
        n=len(z)
        if land is None:land=np.ones(n,bool)
        a,b=np.array(edges).T
        g=csr_matrix((np.ones(len(a)),(a,b)),shape=(n,n))
        g=g.maximum(g.T)
        c,l,r=profile(z,g.indptr,g.indices,land)
        cap=np.full((n,n),-np.inf)
        for i,j in edges:
            if land[i] and land[j]:cap[i,j]=cap[j,i]=min(z[i],z[j])
        for k in range(n):cap=np.maximum(cap,np.minimum(cap[:,k,None],cap[None,k,:]))
        for i in np.flatnonzero(land):
            targets=land&((z>z[i])|((z==z[i])&(np.arange(n)<i)))
            saddle=cap[i,targets].max(initial=-np.inf)
            self.assertEqual(r[i],max(z[i]-max(0.,saddle),0.))
            if targets.any():
                self.assertTrue(targets[l[i]])
                self.assertEqual(z[c[i]],saddle)
        return measure(z,r)
    def test_manual(self):
        p=[(j,j+1) for j in range(4)]
        a=self.check([350,350,150,300,200],p)
        self.assertEqual(a['heights_m'],[350.,300.])
        self.assertTrue(a['different'])
        self.assertFalse(self.check([349,349,150,300,200],p)['different'])
        self.assertFalse(self.check([350,350,151,300,200],p)['multiple'])
        self.assertEqual(self.check([250,-20,150,149,600],p,np.array([1,1,1,1,0],bool))['n'],2)
    def test_random(self):
        rng=np.random.default_rng(48013)
        for _ in range(100):
            n=15
            z=rng.integers(-1,12,n)*50
            e=[(i,int(rng.integers(i))) for i in range(1,n)]
            e.extend(map(tuple,rng.integers(n,size=(16,2))))
            base=self.check(z,e)
            perm=rng.permutation(n)
            moved=self.check(z[np.argsort(perm)],[(perm[i],perm[j]) for i,j in e[::-1]])
            self.assertEqual(base,moved)
    def test_translate(self):
        z=np.array([750,315,580,200])
        edges=[(0,1),(1,2),(2,3)]
        a=self.check(z,edges)
        b=self.check(z+300,edges)
        self.assertEqual(a['range_m'],b['range_m'])
        self.assertEqual(a['n'],b['n'])

if __name__=='__main__':unittest.main()
