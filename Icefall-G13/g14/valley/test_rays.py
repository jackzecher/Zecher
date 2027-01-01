import unittest
import numpy as np
from terrain import Terrain


class Tests(unittest.TestCase):
    def wedge(self, last=3., angle=0., dz=0., dry=(1,)*4):
        x = np.array([[0., 0.], [1., -1.], [1., 1.], [2., 0.]])
        c, s = np.cos(angle), np.sin(angle)
        x = x @ np.array([[c, s], [-s, c]])
        z = np.array([4., 2.4, 1.6, last])+dz
        return Terrain(x, z, [[0,1,2], [1,3,2]], [2,1,2,3], dry)

    def test_ray_to_fold(self):
        for angle in np.linspace(0., 6., 17):
            with self.wedge(angle=angle, dz=700.) as t:
                a = t.walk()
                self.assertEqual(a.mode[0], 2)
                self.assertEqual(a.to[0], 2)
                self.assertEqual(a.left[0], 1)
                self.assertAlmostEqual(a.wa[0], .4)
                self.assertAlmostEqual(a.length[0], np.hypot(1., .2)+.8)
                self.assertAlmostEqual(a.across[0], np.hypot(1., .2))
                legs = t.path(0, True)
                np.testing.assert_allclose(legs[0, 3:6], legs[1, :3], atol=1.e-11)
                self.assertLess(np.max(legs[:, 5]-legs[:, 2]), 0.)
                p = t.profiles([0], [.25], np.array([[.04]]), True)
                np.testing.assert_allclose(p.grade, 0., atol=1.e-11)
                np.testing.assert_allclose(p.end, p.pos[0, 2], atol=1.e-11)

    def test_other_plane(self):
        with self.wedge(last=0.) as t:
            route = t.path(0, True)
            np.testing.assert_allclose(route[0, 3:5], [1., .2], atol=1.e-12)
            np.testing.assert_allclose(route[1, 3:5], [5./3., 1./3.], atol=1.e-12)
            np.testing.assert_array_equal(route[-1, 3:5], [2., 0.])
            self.assertEqual(t.walk().to[0], 3)
            self.assertEqual(t.walk().mode[0], 3)

    def test_fixed_interface(self):
        with self.wedge(dry=(1,0,1,1)) as t:
            self.assertEqual(t.walk().mode[0], 1)
        with self.wedge(dry=(1,1,0,1)) as t:
            self.assertEqual(t.walk().mode[0], 0)

    def test_convergent(self):
        with Terrain([[0,0], [4,0], [0,4], [0,-4]], [4,2,8,8], [[0,1,2],[1,0,3]],
                     [1,1,2,3], [1]*4) as t:
            for use in (0, 1):
                p = t.profiles([0], [.25], np.array([[.1, 1., 2.]]), use)
                np.testing.assert_allclose(p.grade, 1.)
                np.testing.assert_allclose(p.end[0, :, 1], [3.6, 4.5, 5.5])
                np.testing.assert_array_equal(p.breaks, 0)
            self.assertEqual(t.walk().mode[0], 1)

    def test_split(self):
        with self.wedge() as t:
            w = t.walk()
            local = np.zeros((4,2))
            local[0] = (3., 5.)
            local[1] = (.2, .5)
            order = np.arange(4, dtype='i4')[::-1].copy()
            r = t.route(order, [0,1,1,1], local, w.left, w.right, w.wa)
            home, count = t.ownership(order, r, t.rec)
            np.testing.assert_allclose(home, [.6,1.,1.,1.])
            np.testing.assert_array_equal(count, [2,1,1,1])
            np.testing.assert_allclose(r.flow[1], [1.4, 2.5])
            np.testing.assert_allclose(r.flow[2], [1.8, 3.])
            np.testing.assert_allclose(r.flow[1:].sum(0), local.sum(0))

    def test_cycle(self):
        with self.wedge() as t:
            with self.assertRaises(ArithmeticError):
                t.route(np.arange(4), [0,1,1,1], np.zeros((4,2)), t.rec)


if __name__ == '__main__':
    unittest.main()
