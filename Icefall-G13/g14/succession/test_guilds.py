"""Small analytic and causal tests. No development landscape is read."""
import json
import unittest
from types import SimpleNamespace as NS

import numpy as np

from forcing import BETA, DECAY, NAMES, observe, roots
from guilds import Case, equilibrium, neighbourhood, pressure, simulate, step


def fixture(n=1):
    z = np.zeros(n)
    const = lambda x: np.full(n, x, dtype=float)
    fields = {k: z.copy() for k in NAMES}
    fields.update(active=const(330.), heat=const(3300.), warm=const(330.), warm_sum=const(3300.),
                  flat_active=const(330.), flat_heat=const(3300.))
    site = NS(sed=const(2.), depth=const(2.), wind=(z.copy(), z.copy()), spray=z.copy(), flood=z.copy(),
              capacity=const(1.), scar=const(1.e5), burial=const(1.e5), deposited=np.zeros(n, bool),
              exposures=[fields], kernel=(np.arange(n+1), np.arange(n), const(1.)))
    return site


def trajectory(site, **kw):
    return simulate(site, Case(**kw))[0]


class TestExposures(unittest.TestCase):
    def test_equilibrium(self):
        site = fixture(3)
        site.depth[:] = (0., .25, 1.5)
        for b, k in zip(BETA, DECAY):
            np.testing.assert_allclose(equilibrium(site, b),
                                       [roots(1., d, k) for d in site.depth], atol=1.e-14, rtol=0.)

    def test_fraction(self):
        for b, k in zip(BETA, DECAY):
            self.assertEqual(roots(1., 0., k), 1.)
            self.assertAlmostEqual(roots(1., .30, k), (b**30-b**100)/(1.-b**100))
            self.assertEqual(roots(1., 1.25, k), 0.)
            self.assertEqual(roots(0., .01, k), 0.)
        self.assertGreater(roots(1., .20, DECAY[0]), roots(1., .20, DECAY[2]))

    def test_daily(self):
        out = np.zeros((1, len(NAMES)))
        ones = np.ones(1)
        zero = np.zeros(1)
        snow, plant = zero.copy(), ones*.1
        for temp, swe in [(2., .01), (.9, 0.), (3., 0.)]:
            err = observe(np.array([0]), out, temp, 0., .01, ones, .01, 1./365.,
                          zero, ones*.165, ones*.4, ones*.5, .165*.35*ones,
                          -.30*ones, ones, swe*ones, snow, plant)
            self.assertLess(err, 1.e-12)
        rec = dict(zip(NAMES, out[0]))
        self.assertEqual(rec['active'], 1.)
        self.assertEqual(rec['warm'], 2.)
        self.assertEqual(rec['snow'], 1.)
        self.assertAlmostEqual(rec['soil_deficit'], .5)
        self.assertAlmostEqual(rec['rain'], .03)
        self.assertAlmostEqual(rec['tree'], roots(1., .30, DECAY[0]))
        self.assertEqual(rec['saturated'], 0.)


class TestTransitions(unittest.TestCase):
    def test_first_event(self):
        x = np.array([[.1, .05, .2, .15]])
        y = np.zeros_like(x)
        kernel = (np.array([0, 1]), np.array([0]), np.ones(1))
        r = np.array([[.05, .1, .4, .3, .08, .2, .3, .4]])
        step(x, y, np.ones(1), *kernel, r, .5, .025, 2, False)
        inputs = r[0, :4].copy()
        inputs[0] *= .55
        expected = (x[0]*np.exp(-r[0, 4:]*.5) + .5 * inputs / inputs.sum() *
                    (1.-np.exp(-.5*inputs.sum())))
        np.testing.assert_allclose(y[0], expected, atol=1.e-14, rtol=0.)

    def test_no_supply(self):
        site = fixture(3)
        site.exposures[0]['soil_deficit'][:] = site.exposures[0]['active']
        np.testing.assert_array_equal(trajectory(site), 0.)
        self.assertTrue(trajectory(site, dry=False).sum() > 0.)

    def test_cold_buried(self):
        site = fixture()
        site.exposures[0]['active'][:] = 0.
        site.exposures[0]['heat'][:] = 0.
        np.testing.assert_array_equal(trajectory(site), 0.)
        self.assertTrue(trajectory(site, light='no_snow').sum() > 0.)

    def test_persistent_hypoxia(self):
        site = fixture()
        for key in ('tree', 'shrub', 'herb', 'saturated'):
            site.exposures[0][key][:] = site.exposures[0]['active']
        x = trajectory(site)
        np.testing.assert_array_equal(x[0, :3], 0.)
        self.assertGreater(x[0, 3], 0.)
        self.assertGreater(trajectory(site, aeration=0.)[0, 0], 0.)

    def test_zero_propagules(self):
        site = fixture()
        np.testing.assert_array_equal(trajectory(site, background=0.), 0.)
        self.assertEqual(pressure(0., 0.), 0.)
        self.assertAlmostEqual(pressure(1., .025), 1.)
        self.assertLess(pressure(0., .025), pressure(.5, .025))

    def test_footing(self):
        site = fixture(3)
        site.capacity[:] = (0., .4, 1.)
        x = trajectory(site)
        np.testing.assert_array_equal(x[0], 0.)
        self.assertTrue((x.sum(axis=1) <= site.capacity).all())

    def test_age_controls(self):
        site = fixture(3)
        site.scar[0] = 0.
        site.burial[1:] = 0.
        site.deposited[1] = True
        x = trajectory(site)
        y = trajectory(site, history=False)
        np.testing.assert_array_equal(x[0], 0.)
        np.testing.assert_allclose(x[1], y[1]*np.exp(-.05/np.array([.30, .15, .05, .05])))
        np.testing.assert_allclose(x[2], y[2])
        self.assertGreater(trajectory(site, midpoint=True)[0].sum(), 0.)

    def test_storm_and_flood(self):
        site = fixture(3)
        site.flood[0] = .04
        site.wind[0][1] = .1
        x = trajectory(site)
        self.assertGreater(trajectory(site, flood=False)[0, 0], x[0, 0])
        self.assertGreater(trajectory(site, wind=False)[1, 0], x[1, 0])

    def test_reversed_positions(self):
        test = fixture(2)
        test.capacity[0] = .33
        test.kernel = neighbourhood(np.array([0, 1]), np.ones(3),
                                    np.array([0, 1, 3, 4]), np.array([1, 0, 2, 1]),
                                    np.full(4, 20.))
        row, _, weight = test.kernel
        self.assertAlmostEqual(weight[:row[1]].sum(), 1.)
        self.assertLess(weight[row[1]:].sum(), 1.)   # offshore losses
        x = trajectory(test)
        test.kernel = neighbourhood(np.array([1, 0]), np.ones(3),
                                    np.array([0, 1, 3, 4]), np.array([1, 0, 2, 1]),
                                    np.full(4, 20.))
        test.capacity = test.capacity[::-1].copy()
        np.testing.assert_allclose(trajectory(test)[::-1], x, atol=1.e-14, rtol=0.)

    def test_shade(self):
        site = fixture()
        shaded = trajectory(site)[0]
        exposed = trajectory(site, shade=False)[0]
        self.assertGreater(shaded[0], exposed[0])
        self.assertGreater(exposed[2], shaded[2])
        _, hist = simulate(site, keep=30)
        self.assertEqual(hist[-1, 0], shaded[2])


def chronology():
    site = fixture()
    ages = (1, 5, 15, 30, 50, 100, 150, 300, 600)
    reference = {age: trajectory(site, years=age)[0].round(6).tolist() for age in ages}
    steps = [trajectory(site, years=100, substeps=n) for n in (1, 2, 4)]
    errors = [float(abs(a-b).max()) for a, b in zip(steps, steps[1:])]
    print(json.dumps(dict(benign_ages=reference, step_halving_max_change=errors), indent=1))


if __name__ == '__main__':
    import sys
    tests = unittest.main(exit=False, verbosity=2)
    chronology()
    sys.exit(0 if tests.result.wasSuccessful() else 1)
