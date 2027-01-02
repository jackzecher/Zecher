"""Mass, outlet ordering, inventory and limiting cases for daily group storage."""
from pathlib import Path
import sys,unittest
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pool
from census import polygon

class Storage(unittest.TestCase):
    def setUp(self):
        # Two rain-fed arms share a pool. The sill feeds a lower pool,
        # a separate stream joins below that, then two ocean vertices.
        self.m=NS(order=np.arange(9,dtype='i4'),rec=np.array([2,3,4,4,5,6,7,7,8],'i4'),
                  sea=np.array([False]*7+[True,True]))
        group=np.array([-1,-1,0,0,-1,1,-1,-1,-1],'i4')
        self.g=NS(members=group,ptr=np.array([0,0,0,0,0,1,1,2,2,2],'i4'),index=np.array([0,1],'i4'),
            cap=np.array([30.,6.]),area=np.array([8.,14.]),width=np.array([2.4,.8]),pet=np.array([1.,2.]),
            down=np.array([1,-1],'i4'),part=pool.partitions(self.m.order,self.m.rec,group))
        self.local=np.array([30.,12.,3.,5.,9.,2.,4.,.7,.9])
    def test_rating_balance(self):
        store=self.g.cap.copy()
        a=pool.step(self.m,self.g,store,self.local,0.)
        self.assertEqual(a.inflow[0],50.)
        self.assertAlmostEqual(a.inflow[1],11.+a.out[0])
        self.assertAlmostEqual(a.sea,5.6+a.out[1])
        residual=self.local.sum()-a.sea-a.change.sum()
        self.assertLess(abs(residual),1.e-10)
        for k in range(2):
            h=(store[k]-self.g.cap[k])/self.g.area[k]
            self.assertAlmostEqual(a.out[k],86400.*1.6*self.g.width[k]*h**1.5,places=8)
        self.assertEqual(a.q[2],0.)
        self.assertEqual(a.q[3],0.)
    def test_cut_and_restart(self):
        store=np.zeros(2)
        dry=np.zeros(9)
        a=pool.step(self.m,self.g,store,dry,1.)
        self.assertEqual(a.out.sum()+a.sea+a.evap.sum(),0.)
        a=pool.step(self.m,self.g,store,self.local,0.)
        self.assertGreater(a.out.min(),0.)
        restart=store.copy()
        x=pool.step(self.m,self.g,store,dry,0.)
        y=pool.step(self.m,self.g,restart,dry,0.)
        self.assertGreater(x.sea,0.)
        np.testing.assert_array_equal(store,restart)
        np.testing.assert_array_equal(x.q,y.q)
        z=pool.step(self.m,self.g,store,dry,10.)
        self.assertEqual(store.sum()+z.sea,0.)
    def test_capacity_before_release(self):
        stock=np.zeros(2)
        local=np.zeros(9)
        local[0]=20.
        a=pool.step(self.m,self.g,stock,local,0.)
        self.assertEqual(a.sea,0.)
        np.testing.assert_array_equal(stock,[20.,0.])
        local[0]=10.
        a=pool.step(self.m,self.g,stock,local,0.)
        self.assertEqual(a.sea,0.)
        np.testing.assert_array_equal(stock,[30.,0.])
    def test_under_count(self):
        self.g.part[0]=1
        with self.assertRaises(ArithmeticError):pool.step(self.m,self.g,np.zeros(2),self.local,0.)
    def test_bad_volume(self):
        self.local[0]=-5.
        with self.assertRaises(ValueError):pool.step(self.m,self.g,np.zeros(2),self.local,0.)
    def test_clipping(self):
        rng=np.random.default_rng(82115)
        xy=np.array([[0.,0.],[2.,0.],[0.,3.]])
        depth=rng.normal(size=(200,3))
        depth[:3]=[[0.,0.,1.],[0.,1.,-2.],[0.,0.,0.]]
        area,vol=pool.geometry(depth,np.full(len(depth),3.))
        for i,z in enumerate(depth):
            a,v=polygon(xy,z)
            self.assertAlmostEqual(a,area[i],places=11)
            self.assertAlmostEqual(v,vol[i],places=11)
    def test_triangular_banks(self):
        # Vertex 0 is two metres below a sill. The two high sides
        # each meet the spill plane halfway along their length.
        from scipy.sparse import csr_matrix
        tri=np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,1]],'i4')
        adj=np.zeros((5,5))
        for t in tri:
            for i in t:adj[i,t]=1.
        np.fill_diagonal(adj,0.)
        net=csr_matrix(adj)
        mesh=NS(p=net.indptr,nb=net.indices,span=net.data,tri=tri)
        z=np.array([-2.,0.,2.,2.,2.])
        m=NS(stage=np.maximum(z,0.),area=np.ones(5),sea=np.array([0,1,0,0,0],bool),
             rec=np.array([1,1,0,0,0],'i4'),order=np.array([2,3,4,0,1],'i4'),
             xy=np.array([[0.,0.],[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]]),
             pet=np.ones(5),volume=np.array([2.,0.,0.,0.,0.]))
        g=pool.topology(m,mesh,z)
        np.testing.assert_allclose(g.area,[.75])
        np.testing.assert_allclose(g.cap,[.5])
        self.assertEqual(g.sill[0],1)
        m.rec[0]=3
        with self.assertRaises(ValueError):pool.topology(m,mesh,z)

if __name__=='__main__':unittest.main()
