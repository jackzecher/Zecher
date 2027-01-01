"""Deterministic observer controls. Does not load or generate a world."""
import unittest
import numpy as np
from scipy import ndimage as nd
try:
    from . import morphometry as m
except ImportError:
    import morphometry as m


class Survey(unittest.TestCase):
    def test_merge_heights_against_flood_fills(self):
        rng=np.random.default_rng(41)
        for _ in range(15):
            a=rng.random((16,17))*300
            for i,col,parent,pr,_ in m.persistence(a):
                if col is None:
                    self.assertEqual(a.flat[i],a.max())
                    self.assertEqual(pr,a.max())
                    continue
                level=a.flat[col]
                self.assertAlmostEqual(level+pr,a.flat[i])
                # No higher summit until the key col connects.
                labels=nd.label(a>level,m.EIGHT)[0]
                self.assertEqual(a[labels==labels.flat[i]].max(),a.flat[i])
                labels=nd.label(a>=level,m.EIGHT)[0]
                self.assertGreater(a[labels==labels.flat[i]].max(),a.flat[i])
                self.assertEqual(labels.flat[parent],labels.flat[i])

    def test_plateau_and_detached_land(self):
        q=np.tile([0,11,5,8,0,6,0.],(3,1))
        self.assertEqual([v[3] for v in m.persistence(q)],[11,6,3])
        self.assertFalse(m.persistence(np.zeros((2,4))))

    def test_outlets_and_closed_sink(self):
        r=np.asarray([0,0,1,1,0,4,4,6,8])
        ocean=np.arange(len(r))==0
        ids,ends=m.basins(r,ocean,np.ones(9)*1e6)
        self.assertEqual(ids.tolist(),[0,2,2,2,5,5,5,5,0])
        self.assertEqual(ends.tolist(),[1,4])
        with self.assertRaises(ValueError):
            m.basins(np.array([1,0]),np.array([False,False]),np.ones(2)*1e6)

    def test_first_crossing_and_no_crossing(self):
        v=np.array([[0.,20,50,30,45,115],[0,2,3,4,3,4.]])
        self.assertAlmostEqual(m.first_cross(v,30)[0],20+20/3)
        self.assertTrue(np.isnan(m.first_cross(v,100)[1]))
        self.assertEqual(m.longest_run(np.asarray([0,1,0,1,1,1])),slice(3,6))

    def test_divide(self):
        z=np.full((20,20),500.)
        outlets=np.ones_like(z)
        outlets[:,10:]=2
        observations={}
        sites=[]
        m.crests(z,outlets,observations.__setitem__,sites)
        self.assertIn('1.20 km',observations[14])
        self.assertTrue(all(q['minimum_drop_at_120m_m']==0 for q in sites))

    def test_interrupted_wall(self):
        z=np.tile(np.arange(0,210,30.,dtype=float),(8,1))
        mask=np.ones_like(z,bool)
        for full,target,span in [(True,180.,140.),(False,60.,0.)]:
            mask[:,3]=full
            sites=[]
            m.cliffs(z,mask,lambda *args:None,sites)
            self.assertEqual(len(sites),1)
            self.assertEqual(sites[0]['ray_drop_m'],target)
            self.assertEqual(sites[0]['parallel_span_m'],span)


if __name__=='__main__':unittest.main()
