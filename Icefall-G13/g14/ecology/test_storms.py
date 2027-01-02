"""Numerical and physical controls. Run python -B g14/ecology/test_storms.py."""
import os
import unittest

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy.integrate import quad

from observer import COVERS, habitat
from storms import (DAYS, Scenario, Weather, damage, exposure, fit, injury_table,
                    local_scale, succession, winds)


def site(n=9):
    return dict(elevation=np.full(n, 70.), grade=np.full(n, .07),
                northness=np.zeros(n), sediment=np.ones(n),
                rain=np.full(n, 2.), depth=np.ones(n), drought=np.zeros(n),
                submerged=np.zeros(n), floodfreq=np.zeros(n),
                floodage=np.full(n, 400.), scarage=np.full(n, 400.),
                overbank=np.zeros(n), spray=np.zeros(n), water=np.zeros(n, bool),
                climate_shift=0.)


class Controls(unittest.TestCase):
    def test_stations(self):
        for days in DAYS.values():
            shape, scale = fit(*days)
            for expected, threshold in zip(days, [61., 94.]):
                self.assertAlmostEqual(365*np.exp(-(threshold / 3.6 / scale)**shape), expected)

    def test_conditional_damage_quadrature_and_lookup(self):
        for station in ('Puysegur Point', 'South West Cape'):
            k = fit(*DAYS[station])[0]
            for crit in (37.8, 42., 54.):
                for scale in [10.01, 15.573, 21.5376, 25.0894]:
                    def density(v):
                        return (1-(crit/v)**2) * k/scale * (v/scale)**(k-1) * np.exp(-(v/scale)**k)
                    expected = quad(density, crit, np.inf, epsabs=1.e-15)[0]
                    np.testing.assert_allclose(damage(k, scale, crit), expected, rtol=1.e-7, atol=1.e-13)
                    np.testing.assert_allclose(np.interp(scale, *injury_table(k, crit)), expected,
                                               rtol=3.e-5, atol=1.e-11)

    def test_reflection_and_boundaries(self):
        n = 101
        z = np.zeros((n, n))
        sea = np.ones_like(z)
        sea[:, 30:] = 0
        z[:, 40] = 500
        marine, horizon = exposure(z, sea, 0., 120, 1500.)
        self.assertAlmostEqual(marine[50, 10], 1.)
        self.assertAlmostEqual(marine[50, -10], 0.)
        self.assertEqual(horizon[50, 36], 0.)
        self.assertGreater(horizon[50, 45], .3)
        west, reverse = exposure(z[:, ::-1], sea[:, ::-1], 180., 120, 1500.)
        np.testing.assert_allclose(west[50, ::-1], marine[50], atol=1.e-12)
        np.testing.assert_allclose(reverse[50, ::-1], horizon[50], atol=1.e-12)
        # Northward winds sample the south. The first row faces north.
        ocean, north = exposure(z.T[::-1], sea.T[::-1], 90., 120, 1500.)
        np.testing.assert_allclose(ocean[::-1, 50], marine[50], atol=1.e-12)
        np.testing.assert_allclose(north[::-1, 50], horizon[50], atol=1.e-12)
        w = local_scale(marine, horizon, 'Puysegur Point')
        self.assertLess(w[50, 45], w[50, -10])
        self.assertLess(w[50, -10], w[50, 10])

    def test_affine_and_rose(self):
        # Coordinates lie at cell centres on a 640 by 640 grid, dx=60.
        w = Weather.__new__(Weather)
        w.xy = np.array([[30., 30.], [38370., 38370.], [10000., 14000.]])
        y, x = np.indices((640, 640), dtype=float)
        v = w.project((x+.5)*60 + 2*(639.5-y)*60, 60)
        np.testing.assert_allclose(v, w.xy[:, 0] + 2*w.xy[:, 1])
        for case in (Scenario(), Scenario(spread=0.), Scenario(n_sector=7)):
            self.assertAlmostEqual(sum(wt for _, wt in winds(case)), 1.)

    def test_canopy_controls(self):
        kw = site()
        control = habitat.succession(**kw)
        zero = succession(kw, 0., 0.)
        for key in COVERS:
            np.testing.assert_array_equal(zero[key], control[key])
        losses = np.linspace(0, .2, len(kw['elevation']))
        canopy_loss = succession(kw, losses, 0.)
        scrub_loss = succession(kw, 0., losses)
        both_loss = succession(kw, losses, losses)
        self.assertTrue(np.all(np.diff(canopy_loss['forest']) < 0))
        self.assertTrue(np.all(np.diff(canopy_loss['shrub']) > 0))
        np.testing.assert_array_equal(scrub_loss['forest'], control['forest'])
        self.assertTrue(np.all(np.diff(scrub_loss['shrub']) < 0))
        self.assertTrue(np.all(np.diff(both_loss['grass']) > 0))

    def test_grass_is_not_a_forced_complement(self):
        kw = site()
        kw['water'][0] = True
        kw['submerged'][1] = 1.
        kw['scarage'][2] = 0.
        kw['sediment'][3] = 0.
        kw['rain'][4], kw['depth'][4], kw['drought'][4] = 0., 100., 1.
        kw['depth'][5] = 0.
        e = succession(kw, 10., 10.)
        self.assertLess(e['grass'][:5].max(), 1.e-12)
        self.assertGreater(e['wet'][5], .9)
        self.assertGreater(e['grass'][6], .9)

    def test_days_to_years(self):
        # Survival is exactly multiplicative. For constant annual recruitment
        # the closure ODE is a continuous-time approximation to daily pulses.
        daily = np.array([1.e-7, 1.e-5, .001])
        annual = -365.*np.log1p(-daily)
        np.testing.assert_allclose(np.exp(-annual), (1.-daily)**365, atol=1.e-12)
        x = np.zeros_like(daily)
        for _ in range(100 * 365):
            x = x + (1.-x)*(-np.expm1(-.012/365))
            x *= 1-daily
        np.testing.assert_allclose(habitat.closure(.012, annual, 100.), x, atol=2.e-5, rtol=0.)


if __name__ == '__main__':
    unittest.main()
