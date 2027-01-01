"""Analytic, regression, and end-to-end dimensional controls on small arrays."""
import unittest

import numpy as np
from numpy.testing import assert_allclose

from audit import groups
from geometry import invert_event
from observations import measurements, compare
from resistance import (G, N13, ferguson, froude, manning, roughness_layer, comiti,
                        solve_parabola)
from transects import aggregate, roughness, windows, grain_image, grains, matched
from sections import capacity


def reach(dx, areas):
    """Synthetic prismatic control with constant 1 m³/s discharge and 2 m width."""
    x = np.r_[0., np.cumsum(dx)]
    one = np.ones_like(x)
    z = 12-.08*x
    a = np.broadcast_to(areas, x.shape)
    return dict(knots=(x % 20 == 0), dx=np.asarray(dx), valid=np.ones(len(dx), bool), Q=one[:-1],
                W=2*one, W0=2*one, A=a, A0=a, bankW=3*one, bankH=one, skew=0*one,
                bed=z-1., eta=z, z=z, grain=.14*one, donor=None)


class PhysicalLaws(unittest.TestCase):
    def test_invalid_inputs_fail(self):
        for bad in [0., np.nan, np.inf, -1.]:
            for method, args in [(manning, (bad,.03)), (comiti, (.04,bad)),
                                 (ferguson, (.02,bad,.13)), (roughness_layer, (.04,.07,bad)),
                                 (froude, (1.,bad)), (solve_parabola, (1.,.03,2.,1.,bad if bad else .5))]:
                with self.assertRaises(ValueError):
                    method(*args)

    def test_Froude_critical_and_scaling(self):
        q = np.array([.01, .2, 3.])
        assert_allclose(froude(np.cbrt(q*G), q), 1.)
        for model, args in [(ferguson, (.1,)), (roughness_layer, (.2,))]:
            u = model(q, .1, *args)
            assert_allclose(model(q*8, .1, args[0]*4), 2*u)
        assert_allclose(comiti(q*8, .1*4), 2*comiti(q, .1))

    def test_Ferguson_inverse_from_definition(self):
        x = np.logspace(-3, 3)
        d84, slope = .37, .147
        r = x*d84
        f_over_8 = x**-2/2.5**2 + x**(-1/3)/6.5**2
        u = np.sqrt(G*r*slope/f_over_8)
        assert_allclose(ferguson(u*r, slope, d84), u, rtol=1e-11)
        assert np.all(np.diff(u) > 0)

    def test_roughness_layer_inverse(self):
        d = np.logspace(-3, 1)
        sig, s = .125, .135
        u = np.sqrt(G*d*s)*d/sig
        assert_allclose(roughness_layer(u*d, s, sig), u, rtol=1e-11)
        assert_allclose(manning(d*d**(2/3)*np.sqrt(s)/N13, s), d**(2/3)*np.sqrt(s)/N13)

    def test_event_and_mean(self):
        q = np.array([.08, .3, 1., 1.86])
        e = q*np.array([1., 1.1, 3., 4.])
        width = 3.8*np.sqrt(e)
        skew = np.array([.49, .2, -.21, -.49])
        for grain in [None, .4*np.ones_like(q)]:
            state = invert_event(q, e, width, .1, skew, grain)
            self.assertLess(state['relative_closure'], 1.e-9)
            self.assertTrue(np.all(state['h'] <= state['H']))
            self.assertAlmostEqual(state['h'][0], state['H'][0])
            assert_allclose((2/3)*state['h']*state['W']*state['U'], q)
        with self.assertRaises(ValueError):
            invert_event(1., .9, 1., .03, .05)

    def test_fixed_bank(self):
        # Exact G13 crossing with prescribed depth ratio, asymmetric bank, and known Q.
        W, H, S, a, r = 3., .3, .08, -.41, .6
        q = capacity(W*r, H*r*r, S, np.array(a*r))
        u, w, cap = solve_parabola(q, S, W, H, a)
        assert_allclose([w, u], [W*r, q/(W*H*r**3*2/3)])
        self.assertGreater(float(cap), q)
        u, w, cap = solve_parabola(1e3, S, W, H, a, .16)
        self.assertTrue(np.isnan(u) and np.isnan(w) and cap < 1e3)


class Measurement(unittest.TestCase):
    def test_irregular_support(self):
        r = reach([.75,.75,.75,.75,.75,.75], np.arange(7)*.75+1)
        a = aggregate(r, 2)
        b = aggregate(reach([.25]*18, np.arange(19)*.25+1), 2)
        for v in ('Q','U','W','S','mean_area','d50'):
            assert_allclose(a[v], b[v])
        assert_allclose(a['U'], [1/2, 1/4])
        assert_allclose(a['S'], [.08, .08])
        assert_allclose(a['sigma'], 0, atol=1e-12)

    def test_matched_lengths(self):
        t = reach([.875]*200, np.arange(201)/100+1)
        rows = aggregate(t, 80)
        results = matched(t, rows, np.array([True, True]))
        self.assertEqual(results['N'], 2)
        for key in ('20','40','80'):
            self.assertLess(results[key]['max_relative_time_error'], 1.e-10)

    def test_chain_partition(self):
        track = np.arange(13)
        keep = np.ones(12, bool)
        keep[[4, 8]] = False
        lo, hi = windows(track, keep, 2, 1)
        assert_allclose(lo, [1, 6, 10])
        assert_allclose(hi, [3, 8, 12])
        t = reach([1.]*12, 2.)
        t['valid'] = keep
        t['Q'][4] = 99
        t['Q'][8] = 80
        t['Q'][9] = 1.4
        a = aggregate(t, 2)
        assert_allclose(a['Q'], [1, 1, 1, 1.2])
        assert_allclose(a['hi'], [1, 1, 1, 1.4])
        self.assertFalse(groups(a)['S08_21_Q'][-1])
        with self.assertRaises(ValueError):
            aggregate(t, 3, bounds=(np.array([3.]),np.array([6.])))

    def test_roughness_detrends_slope(self):
        z = np.array([[-1., 2., -1.], [0.,0.,0.]])
        assert_allclose(roughness(z + np.arange(3)*3+28), [np.sqrt(2), 0], atol=1e-12)

    def test_log_grain_texture(self):
        pixels = np.array([[0, 255], [255, 0]], np.uint8)
        x = np.array([10,20,30])
        assert_allclose(grains(pixels, x, 10*np.ones(3)), 2.**np.array([-13.,-6.,1.]))
        # The original encoding is a mixed second difference modulo 256.
        px = np.tile(pixels, (640,640))
        delta = np.diff(np.diff(px, axis=1, prepend=0), axis=0, prepend=0)
        h = {'fields':[dict(name='g0', enc='d8', shape=[1280,1280])]}
        np.testing.assert_array_equal(grain_image(h, delta.astype(np.uint8).tobytes()), px)

    def test_observed_rows_and_internal_discrepancy(self):
        sites, levels, *_ = measurements()
        self.assertEqual(len(set(sites)), 10)
        self.assertEqual(len(sites), 29)
        self.assertEqual(np.sum(levels=='middle'), 9)
        # Preserve the discrepancy between reported and recomputed Fr.
        self.assertAlmostEqual(compare()['RC-1b_high']['Fr_obs'], 1.19101669, places=6)


if __name__ == '__main__':
    unittest.main()
