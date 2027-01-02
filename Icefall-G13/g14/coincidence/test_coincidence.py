"""Reduced controls for geometry, temporal support, and compact replay."""
import unittest
from itertools import permutations
from collections import Counter
from types import SimpleNamespace
import numpy as np
from audit import EVIDENCE,check,fetch
from disk import face,relief
from join import path40,gaps


class Tests(unittest.TestCase):
    def test_plane(self):
        tri=np.array([[[-300.,-300.],[300.,-300.],[0.,600.]]])
        for s in (0.,.25,.5,1.,2.,5.):
            z=-tri[:,:,0]*s
            t=face(tri,z)[0]
            x=0. if s==0 else min(60*s,30/s)
            self.assertAlmostEqual(t[0],x*x/120+max(0.,30.-x*s))
            self.assertAlmostEqual(t[1],x)
            self.assertAlmostEqual(t[2],0.)
            if s>0:self.assertAlmostEqual(t[4],30/s)
            else:self.assertTrue(np.isinf(t[4]))
            for R in (40.,60.):
                self.assertAlmostEqual(relief(tri,z,R)[0,0],-s*R)

    def test_permutations(self):
        p=np.array([[-18.,-12.],[31.,-9.],[0.,62.]])
        z=np.array([23.,-45.,-66.])
        # Put the origin on the actual plane.
        z=z-np.linalg.solve(np.c_[p,np.ones(3)],z)[2]
        t=face(p[None],z[None])[0]
        q=relief(p[None],z[None],40.)[0]
        for indices in permutations(range(3)):
            v=list(indices)
            np.testing.assert_allclose(face(p[v][None],z[v][None])[0],t,atol=1.e-9)
            np.testing.assert_allclose(relief(p[v][None],z[v][None],40.)[0],q,atol=1.e-9)

    def test_threshold_edge_and_vertex(self):
        p=np.array([[[20.,0.],[20.,20.],[60.,0.]]])
        for z in ([0.,0.,-30.],[-30.,-30.,0.],[-30.,-30.,-30.]):
            r=face(p,np.array([z]))[0,4]
            self.assertAlmostEqual(r,60. if z[0]==0. else 20.)

    def test_sampled_bounds(self):
        # Random faces away from the origin, including wholly low faces.
        rng=np.random.default_rng(321492)
        p=rng.uniform(-45,45,(800,3,2))
        p[:,:,0]=abs(p[:,:,0])+0.01
        z=rng.uniform(-65,15,(800,3))
        d=face(p,z)[:,0]
        e=relief(p,z,40.)[:,0]
        for _ in range(40):
            bary=rng.dirichlet(np.ones(3),len(z))
            x=(p*bary[:,:,None]).sum(axis=1)
            h=(z*bary).sum(axis=1)
            dist2=(x**2).sum(axis=1)
            self.assertTrue(np.all(d<=dist2/120.+np.maximum(0.,h+30.)+1e-8))
            self.assertTrue(np.all((dist2>40**2)|(e<=h+1e-8)))

    def test_circle_edge(self):
        t=np.array([[[20.,-5.],[20.,5.],[55.,5.]]])
        z=-t[:,:,0]+t[:,:,1]
        expected=-np.sqrt(40.**2-5.**2)+5.
        self.assertLessEqual(relief(t,z,40.)[0,0],expected+1.e-8)
        self.assertTrue(np.isinf(relief(t,z,10.)[0,0]))

    def test_interruption(self):
        z=np.array([60.,29.,32.,22.])
        a=SimpleNamespace(z=z,water=z,valid=np.array([True,True,True,False]),
            length=np.array([20.,20.,18.,0.]),rec=np.array([1,2,3,3]))
        end,peak=path40(a,np.array([0,1]))
        self.assertEqual((end[0],peak[0]),(28.,31.))
        self.assertTrue(np.isnan(end[1]))
        self.assertEqual(peak[1],7.)

    def test_gap_boundaries(self):
        for seq,goal in [('0001',(3,30)),('01000',(3,32)),('000',(3,30)),('11',(0,''))]:
            self.assertEqual(gaps(np.array(list(seq))=='0'),goal)

    def test_summary(self):
        old=fetch(EVIDENCE/'counts.json')
        for s in (281115,321492):
            r=check(s,EVIDENCE)
            self.assertEqual(r,old[str(s)])
            self.assertEqual(r['classes']['s2']['disk60_pass'],0)
            self.assertFalse(r['classes']['added']['survive'])
        self.assertEqual(sum(r['classes']['added']['n'] for r in old.values()),1044)


if __name__=='__main__':unittest.main()
