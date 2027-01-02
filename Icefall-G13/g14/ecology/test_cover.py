"""Exercise the in-memory path with an immutable four-site synthetic state."""
import os
from types import SimpleNamespace
import unittest

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np

from aquifer import _legacy, equilibrium, material, recharge
from provenance import replay, trace
from test_aquifer import transect
from cover import evaluate


def frozen_state():
    pos = np.array([[0., 0.], [20., 0.], [20., 20.], [0., 20.]])
    nn = np.array([1, 2, 3, 0, 2, 0, 1, 3, 0, 2], dtype='i4')
    p = np.array([0, 3, 5, 8, 10], dtype='i4')
    d = np.linalg.norm(pos[nn] - pos[np.repeat(np.arange(4), np.diff(p))], axis=1)
    m = SimpleNamespace(N=4, xy=pos, p=p, nb=nn, L=d, fw=d*.5, area=np.full(4, 100.))
    ocean = np.array([1, 0, 0, 0], dtype='u1')
    rec = np.array([0, 0, 1, 2], dtype='i4')
    order = np.arange(4, dtype='i4')
    bed = np.array([-1., 3., 4., 5.])
    q = np.array([500., 500., 330., 165.])
    l = dict(Q=q, Qfast=q*.4, w=np.maximum(bed, 0.), mode=np.zeros(4, 'u1'),
             rec=rec, ord=order, ocean=ocean)
    sed = np.ones(4)
    wt = _legacy(p, nn, d, m.area, rec, order, bed, *material(sed),
                 recharge(q, l['Qfast'], rec, ocean == 1), ocean)
    f = dict(bed=bed, sed=sed, wtdepth=wt, scar=np.full(4, 400.),
             drought=np.zeros(4), overbank=np.zeros(4), floodfreq=np.zeros(4),
             floodage=np.full(4, 1000.))
    for x in list(f.values())+list(l.values())+list(vars(m).values()):
        if isinstance(x, np.ndarray):
            x.flags.writeable = False
    return SimpleNamespace(mesh=m, f=f, last=l, expo=np.ones(4), t=0., rainN=np.full(4, 2.))


class InMemory(unittest.TestCase):
    def test_snapshot_unchanged(self):
        i = frozen_state()
        base = evaluate(i, hydraulic=False)
        newer = evaluate(i)
        np.testing.assert_array_equal(base.depth, i.f['wtdepth'])
        self.assertFalse(np.shares_memory(base.depth, i.f['wtdepth']))
        self.assertGreater(np.max(abs(newer.depth-base.depth)), 0.)
        self.assertAlmostEqual(newer.return_flow.sum(), 300., places=5)
        self.assertEqual(newer.fractions['grass'][0], 0.)
        self.assertLess(newer.diagnostics['ledger']['closure'], 1.e-8)

    def test_first_hit_excludes_reentry(self):
        # Ten m³/yr cross both target cells in sequence. Another twenty
        # return to the surface at the source without ever reaching either.
        net = transect([4., 3., 2., 1., 0.], [30., 0., 0., 0., 0.], [0, 0, 0, 0, 1], trans=10.)
        depth, returns, _ = equilibrium(net)
        target = np.array([False, True, False, True, False])
        p, ledger = trace(net, depth, returns, target)
        self.assertAlmostEqual(p[0], 1/3)
        self.assertAlmostEqual(ledger['unique_total'], 10.)
        self.assertAlmostEqual(ledger['gross_import'], 20.)
        self.assertAlmostEqual(ledger['gross_export'], 20.)

    def test_recharge_includes_previous_storage(self):
        i = frozen_state()
        # Same weather and rock for each site. Water starts above soil capacity.
        # Ocean contribution is zero. Ice reduces evapotranspiration.
        i.f.update(sed=np.zeros(4), gw=np.full(4, .10), bed=np.zeros(4))
        i.last['mode'] = np.array([0, 0, 1, 0], dtype='u1')
        evap = (2.*.61 / np.sqrt(2.**2+.61**2)) * .45
        net = 2. - evap*np.array([1., 1., .12, 1.])
        recharge = net*.18/(1.+.4*net)
        end = .06*recharge+(.10-.06*recharge)*np.exp(-1./.06)
        self.assertLess(end.max(), .04)
        expected = 100.*(recharge+.10-end)
        expected[0] = 0.
        terms, difference = replay(i, expected)
        self.assertLess(difference, 1.e-10)
        self.assertTrue((terms['storage_change'][1:] < 0.).all())
        self.assertGreater(terms['slow'][2], terms['slow'][1])
        for x in terms.values():
            self.assertEqual(x[0], 0.)
        with self.assertRaises(AssertionError):
            replay(i, np.zeros(4))

    def test_guards(self):
        i = frozen_state()
        with self.assertRaises(ValueError):
            evaluate(i, hydraulic=False, multiplier=.5)
        with self.assertRaises(TypeError):
            evaluate(i, wind=True)
        i.t = 100.
        with self.assertRaises(ValueError):
            evaluate(i)


if __name__ == '__main__':
    unittest.main()
