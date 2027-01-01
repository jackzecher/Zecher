"""Run with python engine/test_habitat.py. Mechanism checks, not acceptance evidence."""
import unittest
from types import SimpleNamespace
import numpy as np
import habitat
import kinds

def potential(**updates):
    base=dict(elevation=100.,grade=.01,northness=0.,sediment=1.,rain=2.,
              depth=1.,drought=0.,submerged=0.,floodfreq=0.,floodage=500.,
              scarage=500.,overbank=0.,spray=0.,water=False)
    return habitat.succession(**(base|updates))

class TestCover(unittest.TestCase):
    def test_conditional_succession(self):
        self.assertEqual(potential(scarage=0.)['bare'],1.)
        self.assertGreater(potential(scarage=9.)['grass'],potential(scarage=90.)['grass'])
        self.assertGreater(potential(scarage=30.)['shrub'],potential(scarage=9.)['shrub'])
        self.assertGreater(potential(scarage=500.)['forest'],potential(scarage=30.)['forest'])
        self.assertGreater(potential(floodage=0.,overbank=.3)['bare'],potential(floodage=500.,overbank=.3)['bare'])
        self.assertGreater(potential(floodage=500.,overbank=.3)['forest'],potential(floodage=9.,overbank=.3)['forest'])

    def test_moisture(self):
        self.assertGreater(potential(depth=0.)['wet'],potential(depth=.3)['wet'])
        self.assertGreater(potential(depth=.3)['grass'],potential(depth=0.)['grass'])
        self.assertGreater(potential(depth=1.)['forest'],potential(depth=.3)['forest'])
        self.assertLess(potential(floodfreq=.03)['forest'],potential()['forest'])
        self.assertLess(potential(drought=1.)['grass'],potential(drought=.55)['grass'])
        self.assertEqual(potential(depth=20.,rain=0.)['bare'],1.)
        for val in [dict(submerged=1.),dict(water=True),dict(sediment=0.)]:
            self.assertEqual(potential(**val)['bare'],1.)

    def test_mountain(self):
        cold=potential(elevation=1050.,northness=-.4)
        warm=potential(elevation=1050.,northness=.4)
        self.assertLess(cold['forest'],warm['forest'])
        self.assertGreater(potential(climate_shift=-8.)['bare'],potential()['bare'])
        self.assertGreater(potential(grade=2.)['bare'],potential()['bare'])

    def test_partition(self):
        r=np.random.default_rng(35)
        def sample(mx):return r.random(10000)*mx
        data=dict(elevation=sample(2500),grade=sample(2),northness=sample(2)-1,
                  sediment=sample(5),rain=sample(6),depth=sample(4),drought=sample(1),
                  submerged=sample(1),floodfreq=sample(1),floodage=sample(300),
                  scarage=sample(500),overbank=sample(10),spray=sample(1),water=sample(1)<.1)
        a=potential(**data)
        values=np.array([a[k] for k in ['forest','grass','shrub','wet','bare']])
        self.assertTrue(np.all((values>=0)&(values<=1)))
        np.testing.assert_allclose(values.sum(axis=0),1.,rtol=0,atol=2.e-15)
        self.assertTrue(np.all(a['bare'][data['water']]==1))
        perm=r.permutation(10000)
        b=potential(**{k:v[perm] for k,v in data.items()})
        for key in a:
            np.testing.assert_array_equal(a[key][perm],b[key])

    def test_mask_and_diagonals(self):
        # Diagonal grass cells count at exactly one half, exclude 5 cm standing water.
        z=np.ones((6,6))
        g=np.eye(6)*.5
        d=np.zeros_like(z)
        d[2,2]=.05
        stats=habitat.metrics(z,d,g,60)
        self.assertEqual(stats['grass_patches'],2)
        self.assertAlmostEqual(stats['grass_majority_km2'],.018)
        self.assertAlmostEqual(stats['grass_largest_km2'],.0108)
        self.assertAlmostEqual(stats['grass_equivalent_km2'],.009)

    def test_mesh_plane_and_observer_purity(self):
        xy=np.array([[0.,0],[2,.6],[.1,2.5],[-1.5,-1.3]])
        src=np.repeat(np.arange(4),3)
        nb=np.array([i for j in range(4) for i in range(4) if i!=j])
        M=SimpleNamespace(N=4,p=np.arange(0,13,3),xy=xy,nb=nb,
                          L=np.linalg.norm(xy[nb]-xy[src],axis=1),area=np.ones(4))
        b=46.+.3*xy[:,0]-.4*xy[:,1]
        _,sl,north=kinds.slopes(M,b)
        np.testing.assert_allclose(sl,.5)
        np.testing.assert_allclose(north,.4/np.sqrt(1.25))
        L=dict(ocean=np.zeros(4),mode=np.zeros(4),w=b.copy(),Q=np.zeros(4))
        f=dict(bed=b,sed=np.ones(4),floodfreq=np.zeros(4),floodage=np.full(4,1e5),
               overbank=np.zeros(4),drought=np.zeros(4),wtdepth=np.array([0.,.25,1.,1.8]))
        I=SimpleNamespace(mesh=M, f=f,last=L,expo=np.zeros(4),t=0.,rainN=np.ones(4)*3.)
        before={k:v.copy() for k,v in (L|f).items()}
        K,h,o,e=kinds.kinds(I,with_habitat=True)
        for key,v in (L|f).items():np.testing.assert_array_equal(v,before[key])
        self.assertEqual(K[0],7)
        self.assertEqual(K[2],9)
        self.assertEqual(K[1],12)

if __name__=='__main__':
    unittest.main(verbosity=2)
