"""Synthetic checks of topology, sampling, orientation, measurement and matching."""
import unittest
import numpy as np
from scipy import ndimage as ndi

from length import limited
from facets import design, fit, inspect, mask
from fields import azimuthal_shade, cell_center
from terrain import (Surface, condition, interiors, lowland, observe, prominence, rates,
                     setback, valley_cuts)
from sites import choose, context, crop, analogue
from plates import shade


def direct(a, boundary):
    """Check the flood sweep independently by labeling every superlevel set."""
    result = np.zeros_like(a)
    frame = ~setback(a.shape, 1)
    flat = np.arange(a.size).reshape(a.shape)
    for r, c in np.ndindex(a.shape):
        elder = (a > a[r,c]) | ((a == a[r,c]) & (flat < flat[r,c]))
        if boundary:
            elder |= frame
        result[r,c] = a[r,c]
        for level in np.unique(a[a <= a[r,c]])[::-1]:
            components = ndi.label(a >= level, np.ones((3, 3)))[0]
            if (elder & (components == components[r,c])).any():
                result[r,c] = a[r,c]-level
                break
    return result


def dummy(z):
    return Surface(z=z, high=z>200, low=z<=200,
                   lo=np.zeros_like(z), hi=np.zeros_like(z), cuts=np.zeros((4,)+z.shape))


class Check(unittest.TestCase):
    def test_brute_force(self):
        rng = np.random.default_rng(971)
        for i in range(12):
            z = rng.integers(0, 7, (5, 7)).astype(float)
            for x, flag in zip(prominence(z), [True, False]):
                np.testing.assert_array_equal(x, direct(z, flag))

    def test_known_pass(self):
        z = np.zeros((5, 7))
        z[2, 1:6] = (350, 280, 210, 270, 300)
        lo, hi = prominence(z)
        self.assertEqual(90, lo[2,5])
        self.assertEqual(350, hi[2,1])
        np.testing.assert_array_equal(lo,hi)
        z[2,6] = 280
        lo, hi = prominence(z)
        self.assertEqual(20, lo[2,5])
        self.assertEqual(90, hi[2,5])
        self.assertEqual(140, lo[2,1])

    def test_plateau(self):
        z = np.zeros((5, 5))
        z[1:4, 1:4] = 123.
        lo, hi = prominence(z)
        self.assertEqual(123., lo[1,1])
        self.assertEqual(123., hi.sum())

    def test_rotation(self):
        z = np.random.default_rng(544).uniform(0., 900., (21, 23))
        for p, pr in zip(prominence(z), prominence(np.rot90(z))):
            np.testing.assert_array_equal(np.rot90(p), pr)
        c = valley_cuts(z)
        cr = valley_cuts(np.rot90(z))
        np.testing.assert_array_equal(np.rot90(c[[1,0,3,2]], axes=(1,2)), cr)

    def test_cut_limits(self):
        z = np.array([[210,170,170,250,60,400,210,237,193,315]], float)
        c = valley_cuts(z)
        np.testing.assert_array_equal(c[0,0], [0,40,0,0,0,0,27,0,122,0])
        self.assertEqual(0., c[1:].sum())

    def test_limited(self):
        x = np.array([[450,300,180,150,230,100,110,145,350,60,350]])
        valid, cuts = limited(x,2)
        self.assertFalse(valid[0,7])
        self.assertTrue(valid[0,6])
        self.assertEqual(80,cuts[0,3])
        self.assertEqual(45,cuts[0,5])
        self.assertEqual(125,cuts.sum())
        _, c = limited(x,1)
        self.assertEqual(30,c[0,3])

    def test_zero_area(self):
        row = rates({k: 0 for k in ['summits_lower','summits_upper','NS','EW','SE','SW']}, 0, 60)
        self.assertTrue(all(value is None for value in row.values()))
        empty = dummy(np.zeros((7, 7)))
        match = list(condition({'a': empty}, 'a'))[0]
        self.assertEqual(0, match['bins'])
        self.assertIsNone(match['axial_per_km'])

    def test_weighting(self):
        a = np.full((20, 20), 260.)
        a[:5] = 510.
        b = np.full_like(a, 260.)
        b[:15] = 510.
        x, y = dummy(a), dummy(b)
        x.lo[:5] = y.lo[:15] = 120
        wa, wb = list(condition({'x': x, 'y': y}, 'x'))[0::4]
        self.assertEqual(2, wb['bins'])
        self.assertAlmostEqual(25/.0036, wa['summits_lower_per100km2'])
        self.assertAlmostEqual(wa['summits_lower_per100km2'], wb['summits_lower_per100km2'])

    def test_clearance(self):
        mask = setback((11, 11), 2)
        row = interiors(mask, mask, 60.)
        self.assertEqual(49, row['lowland_cells'])
        self.assertEqual(9, row['cells_120'])
        self.assertEqual(0, row['cells_240'])
        mask[5,5] = False
        self.assertEqual(0, interiors(mask, mask, 60.)['cells_120'])

    def test_lowland(self):
        x = np.tile(np.arange(11), (11,1))
        self.assertTrue(lowland(x+2., 60.).all())
        self.assertFalse(lowland(x*10.+2., 60.).any())
        self.assertFalse(lowland(x*0., 60.).any())

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            observe(np.zeros((23,23)), 60)
        z = np.zeros((384,384))
        z[1,1] = np.nan
        with self.assertRaises(ValueError):
            observe(z,60)

    def test_registration(self):
        self.assertEqual(cell_center('281115', 0, 0), [7710., 30690.])
        a = np.arange(153*153, dtype=float).reshape(153,153)
        b = a.reshape(51,3,51,3).mean((1,3))
        self.assertEqual(crop(a,(25,25),3)[76,76], crop(b,(25,25))[25,25])
        self.assertEqual(crop(a,(25,25),3).shape, (153,153))

    def test_shading(self):
        z = np.arange(99, dtype=float).reshape(9,11)
        for az in (315, 65):
            np.testing.assert_array_equal(shade(z,60,az),np.asarray(azimuthal_shade(z,az)))
            np.testing.assert_array_equal(shade(z,60,az),shade(z/3,20,az))

    def test_site_rules(self):
        g = dummy(np.full((80,80), 300.))
        g.lo[31:34, 33] = [120,90,80]
        g.cuts[0:2, 29,29] = [70,70]
        stats = context(g)
        self.assertEqual((32,33), choose(g,stats,'summit',111))
        self.assertEqual((29,29,0), choose(g,stats,'hollow',111))
        self.assertIsNone(choose(g,stats,'lowland',111))
        self.assertEqual((25,25), choose(g,stats,'F1 cluster',111))
        far = dummy(np.full((80,80), 500.))
        maps = {'Milford':far,'Doubtful':g,'Clinton':g,'source':g}
        allstats = {k:context(v) for k,v in maps.items()}
        k, rc, score = analogue(maps,allstats,'source',(26,26),'F1 cluster')
        self.assertEqual((k,rc,score), ('Doubtful',(25,25),0.))


class FacetCheck(unittest.TestCase):
    def test_fold_predictions(self):
        for n in (6,12):
            geometry = design(n)
            disk, odd, normals, hinge, q = geometry
            data = np.random.default_rng(n).normal(850,45,(9,disk.sum()))
            result = fit(data, geometry)
            for obs, row in zip(data,result):
                total_h = total_q = 0.
                angles = []
                for train in (odd,~odd):
                    # Full least squares on every orientation, independent from the fast solver.
                    def sse(mat):
                        coef = np.linalg.lstsq(mat[train],obs[train],rcond=None)[0]
                        err = np.square(mat @ coef-obs)
                        return err[train].sum(), err[~train].sum()
                    candidates = [sse(np.column_stack((q[:,:3],v))) for v in hinge.T]
                    pick = min(range(16),key=lambda j:candidates[j][0])
                    total_h += candidates[pick][1]
                    total_q += sse(q)[1]
                    angles.append(pick)
                np.testing.assert_allclose(row[2:], [np.sqrt(total_h/disk.sum()),
                                                     np.sqrt(total_q/disk.sum()),*angles],atol=1e-9)

    def test_ridge_and_trough(self):
        y,x = np.mgrid[-25:26,-25:26]*60.
        for sign in (-1,1):
            s = inspect(1200+.1*x+sign*.5*abs(x),360)
            j = np.flatnonzero(np.nonzero(s.high)[1]==25)
            self.assertTrue(mask(s,sign)[j].all())
            self.assertFalse(mask(s,-sign).any())
            np.testing.assert_allclose(s.result[j,1],180.)
            np.testing.assert_allclose(s.result[j,2],0.,atol=1e-8)

    def test_no_one_sided_slope(self):
        y,x = np.mgrid[-25:26,-25:26]*60.
        s = inspect(2200+.6*x+.5*abs(x),360)
        self.assertFalse(mask(s,1).any())
        self.assertFalse(mask(s,-1).any())

    def test_quadratic_rejected(self):
        y,x = np.mgrid[-25:26,-25:26]*60.
        s = inspect(500+.002*x*x+.0008*x*y+.001*y*y,720)
        self.assertFalse(mask(s,1).any())
        np.testing.assert_allclose(s.result[:,3],0.,atol=1e-8)


if __name__ == '__main__':
    unittest.main()
