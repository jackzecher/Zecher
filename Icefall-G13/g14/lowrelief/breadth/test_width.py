"""Synthetic checks for the conditional breadth observer."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import width as w


class TestWidth(unittest.TestCase):
    def test_disk(self):
        self.assertEqual([w.disk(r).sum() for r in w.RADII],[13,49,113])
        z=np.full((51,51),65.)
        z[25,29]=0.
        _,_,v=w.measures(z,4,True)
        self.assertEqual([k[25,25] for k in v[:3]],[False,True,False])
        z[25,29]=100.
        _,_,v=w.measures(z,4,True)
        self.assertEqual([k[25,25] for k in v[:3]],[False,False,True])
        z[:]=100.
        _,_,v=w.measures(z,4,True)
        self.assertTrue(all(k[25,25] for k in v[4:]))
        self.assertEqual(v[3][25,25],49)

    def test_chain(self):
        # Every opposite pair can be reconciled separately under 4 m. Each two-edge
        # path crosses 38.4 m, too much for two gentle grades and 4 m end to end.
        _,x=np.mgrid[-25:26,-25:26]
        z=100+np.where(x%2,0.,9.6*x)
        selected,_,v=w.measures(z,2,True)
        self.assertTrue(selected[25,25])
        self.assertTrue(v[8][25,25])
        self.assertFalse(v[9][25,25])
        self.assertAlmostEqual(w.required(z,2,selected)[25,25],38.4-2*w.MAX_RISE)

    def test_actual_perturbations(self):
        rng=np.random.default_rng(409)
        y,x=np.mgrid[-26:27,-26:27]
        z=80.+np.sin(x*.25)*4+6*x+3*y+rng.uniform(-.8,.8,x.shape)
        chosen,_,v=w.measures(z,4,True)
        # No datum changes in the central disk. Only compare anchors that stay gentle.
        self.assertTrue(chosen.any())
        for b,k in ((2,4),(4,7)):
            for _ in range(50):
                perturbed=z+rng.uniform(-b/2,b/2,z.shape)
                grade=w.s.angles(perturbed,w.STEP)
                actual=w.ndi.minimum_filter(grade<8,footprint=w.disk(4))
                valid=chosen&(grade<8)
                self.assertTrue(np.all((~v[k]|actual)[valid]))
                self.assertTrue(np.all((~actual|v[k+2])[valid]))

    def test_rotational_symmetry(self):
        z=np.random.default_rng(432).normal(100,4,(57,57))
        _,_,u=w.measures(z,4,True)
        _,_,v=w.measures(np.rot90(z),4,True)
        for x,y in zip(u,v):
            np.testing.assert_array_equal(x,np.rot90(y,-1))


if __name__=='__main__':
    unittest.main()
