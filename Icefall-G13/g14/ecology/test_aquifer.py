"""Synthetic water balance, monotonicity, refinement and rejection tests."""
import os
import unittest

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy.special import lambertw

from aquifer import Network, equilibrium, recharge


def transect(surface, supply, outlet, dx=1., trans=1000., decay=2.):
    """A one-metre-wide cross section of equally spaced groundwater nodes."""
    n = len(surface)
    q = [[j for j in (i-1, i+1) if 0 <= j < n] for i in range(n)]
    return Network(np.r_[0, np.cumsum([len(v) for v in q])].astype('i4'),
                   np.concatenate(q).astype('i4'), np.full(2*n-2, 1./dx),
                   np.array(surface, float), np.full(n, trans), np.full(n, decay),
                   np.array(supply, float), np.array(outlet, 'u1'))


def profile(n):
    length, rate, top, stage, decay, t = 100., .05, 10., 8.5, 2., 1000.
    dx = length / n
    # Terminal half-cell recharge drains at the fixed head.
    section = transect([top] * n + [stage], [rate*dx*.5] + [rate*dx]*(n-1) + [rate*dx*.5],
                       [0] * n + [3], dx=dx, trans=t, decay=decay)
    # The steady 1-D Boussinesq flux at x is rate*x. Integrate
    # -T0 exp((head-top)/decay) dhead/dx = rate*x with head(L) = stage.
    x = np.linspace(0, length, n+1)
    h = top + decay * np.log(np.exp((stage-top)/decay) +
                             rate * (length**2 - x**2) / (2*decay*t))
    dep, _, report = equilibrium(section, max_steps=80000, tolerance=1.e-10)
    return float(np.max(abs((section.bed-dep)-h))), report


class Controls(unittest.TestCase):
    def test_recover_increment(self):
        rec = np.array([2, 2, 3, 3])
        ocean = np.array([False, False, False, True])
        net = recharge(np.array([10., 10., 25., 25.]), np.array([4., 7., 12., 12.]), rec, ocean)
        np.testing.assert_array_equal(net, [6., 3., 4., 0.])
        with self.assertRaises(ValueError):
            recharge(np.array([10., 10., 25., 25.]), np.array([4., 7., 20., 20.]), rec, ocean)

    def test_flat_saturation_and_both_coasts(self):
        valley = transect([0., 1., 1., 1., 0.], [0., 2000., 1., 2000., 0.], [1, 0, 0, 0, 1])
        depth, seepage, flow = equilibrium(valley)
        np.testing.assert_array_equal(depth, np.zeros(5))
        np.testing.assert_allclose(seepage, [1000., 1000., 1., 1000., 1000.])
        self.assertAlmostEqual(flow['exports_m3yr']['ocean'], 2000.)

    def test_exact_single_site(self):
        section = transect([10., 0.], [5., 0.], [0, 1])
        dep, seepage, _ = equilibrium(section)
        # 5 = 1000 H exp((H-10)/2), for a one-square-metre source cell.
        head = 2*lambertw(5.*np.exp(5.)/2000.).real
        self.assertAlmostEqual(10.-dep[0], head)
        self.assertAlmostEqual(seepage[1], 5.)

    def test_outlet_never_injects(self):
        tran = transect([20., 4., 0.], [0., 100., 0.], [2, 0, 1])
        depth, exports, _ = equilibrium(tran)
        self.assertGreater(depth[1], 0)
        np.testing.assert_allclose(exports, [0, 0, 100])

    def test_convergence(self):
        errors = []
        for n in (8, 16, 32):
            err, ledger = profile(n)
            errors.append(err)
            self.assertAlmostEqual(ledger['exports_m3yr']['channel'], 5.)
        self.assertLess(errors[1]/errors[0], .6)
        self.assertLess(errors[2]/errors[1], .6)
        self.assertLess(errors[2], .01)

    def test_reject_invalid_mesh_and_source(self):
        section = transect([10., 0.], [5., 0.], [0, 1])
        with self.assertRaises(ValueError):
            equilibrium(section, factor=float('inf'))
        section.source[1] = np.nan
        with self.assertRaises(ValueError):
            equilibrium(section)
        section.source[1] = 0.
        section.nb[1] = -1
        with self.assertRaises(ValueError):
            equilibrium(section)

    def test_order_and_conductivity(self):
        tran = transect([0., 1., 2., 2., 1., 0.], [0., 1., 4., 3., 2., 0.], [1, 0, 0, 0, 0, 1])
        dep = equilibrium(tran)[0]
        np.testing.assert_allclose(dep, equilibrium(tran, reverse=True)[0], atol=1.e-8)
        self.assertTrue(np.all(equilibrium(tran, factor=2.)[0][1:-1] > dep[1:-1]))
        with self.assertRaises(ArithmeticError):
            equilibrium(tran, max_steps=1)
        tran.geometry[0] *= .5
        with self.assertRaises(ValueError):
            equilibrium(tran)


if __name__ == '__main__':
    unittest.main()
