"""Synthetic checks use no model or human outcomes. Run from Icefall-G13."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from directional import chords, positions, summarize, summarize_blocks
from fields import DX, SCRATCH, digest, save_json
from regional import strata, wmedian
from valleys import follow, separated, sources
from packet import candidates, orient
from review import aggregate, freeze, locate, read_votes, leakage


class DirectionalTests(unittest.TestCase):
    def setUp(self):
        self.r, self.c = np.mgrid[-40:41, -40:41] * DX
        self.plane = 3000. + .28*self.r + .35*self.c

    def test_plane(self):
        rc, unit, _ = positions(self.plane)
        self.assertEqual(rc.shape[1], 49**2)
        for t, longitudinal in chords(self.plane, rc, unit).values():
            np.testing.assert_allclose(t, 0., atol=1.e-10)
            np.testing.assert_allclose(longitudinal, 0., atol=1.e-10)

    def test_known_ridge_hollow(self):
        for sign in (-1, 1):
            z = 3000. + .5*self.r + sign*.0001*self.c**2
            rc, unit, slope = positions(z)
            at_mid = (rc[1] == 40)
            self.assertTrue(at_mid.any())
            np.testing.assert_allclose(slope[at_mid], np.rad2deg(np.arctan(.5)))
            for h, (t, longitudinal) in chords(z, rc, unit).items():
                np.testing.assert_allclose(t[at_mid], sign*.0001*h*h, atol=1.e-10)
                np.testing.assert_allclose(longitudinal[at_mid], 0., atol=1.e-10)

    def test_rotation_and_reflection(self):
        z = self.plane + 30.*np.cos(self.c/210.) + 18.*np.sin(self.r/180.)
        def stats(surface):
            rc, unit, _ = positions(surface)
            return list(summarize(chords(surface, rc, unit), slice(None)).values())
        for other in (np.fliplr(z), np.rot90(z), np.rot90(np.flipud(z), 3)):
            np.testing.assert_allclose(stats(z), stats(other), rtol=1.e-9, atol=1.e-9)

    def test_land_support_and_block_minimum(self):
        z = self.plane.copy()
        z[40, 40] = 60.
        rc, unit, _ = positions(z)
        self.assertEqual(rc.shape[1], 49**2 - 15**2)
        idx = np.arange(len(rc[0]))
        self.assertNotIn('T_m_120', summarize_blocks(chords(z, rc, unit), idx, idx % 4))
        self.assertIn('T_m_120', summarize_blocks(chords(z, rc, unit), idx, idx % 5))

    def test_constant_slope_calipers(self):
        where, feats = candidates(self.plane, 17)
        r, c = where[0]
        self.assertEqual(tuple(where[0]), (0, 0))
        self.assertTrue(np.all(feats[:, 0] == 1.))
        self.assertTrue(np.all(feats[:, 1] == 0.))
        np.testing.assert_allclose(feats[:, 2], np.rad2deg(np.arctan(np.hypot(.28, .35))))
        self.assertAlmostEqual(feats[0, 3], np.log(np.std(self.plane[r:r+17, c:c+17])))

    def test_orientation_inverse(self):
        z = np.arange(384**2).reshape((384, 384))
        for turn in range(4):
            for mirror in (True, False):
                rec = dict(source='Haast', n=17, top_left_rc=[52, 76], mirror=mirror,
                           turns_ccw=turn)
                crop = orient(z, rec)
                for i, j in [(5, 7), (8, 8), (0, 0), (16, 16)]:
                    p = locate(rec, (j+.5)*100/17, (i+.5)*100/17)
                    self.assertEqual(z[tuple(p['row_col'])], crop[i, j])


class SealTests(unittest.TestCase):
    def test_minimum_and_errors(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as td:
            csv = Path(td)/'sample.csv'
            head = 'id,naturalness,quality,call,confidence,observations\n'
            for row in ('id,0,2,real,50,"bad"\n', 'id,4,4,real,101,"bad"\n',
                        'id,4,4,sim,50,"bad"\n', 'id,4,4,real,50,""\n',
                        'id,4,4,real,50,"row"\nid,4,4,real,55,"again"\n'):
                csv.write_text(head+row)
                with self.assertRaises(ValueError):
                    read_votes(csv)
            with self.assertRaises(ValueError):
                freeze(Path(td), [csv, csv, csv])

    def test_cutoff(self):
        rec = {name: {'model': i % 2 == 0, 'pair': i // 2}
               for i, name in enumerate('abcd')}
        votes = {str(i): {k: dict(naturalness=5 if k == 'd' else 4,
                                  quality=4, call='real') for k in rec} for i in range(3)}
        self.assertEqual(aggregate(rec, votes)['failed_metrics'], [])
        votes['0']['a']['naturalness'] = 3
        self.assertEqual(aggregate(rec, votes)['failed_metrics'], ['naturalness_mean_gap'])
        for v in votes.values():
            v['a']['quality'] = 3
        self.assertIn('quality_median', aggregate(rec, votes)['failed_metrics'])


    def test_seal_and_tamper(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as td:
            folder = Path(td)
            key = folder/'key.json'
            save_json(key, {'records': {'TEST': {}}})
            save_json(folder/'lock.json', {'key.json': digest(key)})
            paths = [folder/f'{i}.csv' for i in range(3)]
            for i, path in enumerate(paths):
                path.write_text('id,naturalness,quality,call,confidence,observations\n'
                                f'TEST,3,4,real,60,"example {i}"\n')
            with self.assertRaises(ValueError):
                freeze(folder, paths[:2])
            self.assertEqual(len(freeze(folder, paths)), 3)
            paths[0].write_text(paths[0].read_text().replace('60', '61'))
            with self.assertRaises(ValueError):
                freeze(folder, paths)

    def test_leak_warning(self):
        group = {0: dict(features=[.8, .2, 25., 5.], model=True, prior_overlap_fraction=.2),
                 1: dict(features=[.8, .15, 25., 5.], model=False, prior_overlap_fraction=.1)}
        results = leakage(group)
        self.assertEqual(results['prior_indicator_accuracy'], 1.)
        self.assertEqual(results['posthoc_best_single_threshold_accuracy'], [.5, 1., .5, .5])


class ExploratoryTests(unittest.TestCase):
    def test_common_support_weights(self):
        m = (np.full(5, 12.), np.array([[2, 6]]*3 + [[2, 9]]*2), {})
        c = (np.full(5, 14.), np.array([[2, 6]]*2 + [[2, 9]]*2 + [[2, 7]]), {})
        status, i, j, weights = strata(m, c, 8, 20, 2, minimum=2)
        self.assertEqual((len(i), len(j), status['strata']), (5, 4, 2))
        np.testing.assert_array_equal(weights, [1.5, 1.5, 1., 1.])
        self.assertEqual(wmedian(np.array([2., 1., 5., 4.]), weights), 2.)
        self.assertEqual(wmedian(np.array([1., 3., 7., 2.]), np.ones(4)), 2.)

    def test_trace_and_thinning(self):
        rec = np.array([1, 4, 1, 4, -1, 4])
        upstream = sources(rec, np.array([1., 3., 1., 1., 6., 1.]))
        self.assertEqual(upstream[4], 1)
        self.assertEqual(upstream[1], 0)
        actual = follow((2, 3), np.array([9., 6., 7., 1., 2., 4.]), rec, 0, 90.)
        np.testing.assert_allclose(actual, [.5, 1., 4.])
        rc = np.array([[0, 0], [0, 10], [0, 55], [10, 56], [30, 20]])
        keep = separated(rc, np.arange(5))
        self.assertEqual(len(keep), 3)


if __name__ == '__main__':
    unittest.main()
