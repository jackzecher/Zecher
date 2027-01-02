"""Read-only G13 snapshot interface and unchanged lowland patch measurements."""
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'validation')]
from maturity import Field, function_copy, patch
import habitat
import kinds
import world

COVERS = ('forest', 'shrub', 'grass', 'wet', 'bare')


def snapshot(folder, seed):
    """Extract only fields needed by G13 kinds, without its compiled library."""
    with np.load(Path(folder) / str(seed) / 'stage6.npz', allow_pickle=False) as z:
        if z['t'] != 0 or int(z['seed']) != seed:
            raise ValueError('Expected modern stage 6 at the requested seed')
        mesh = SimpleNamespace(**{k: z[k] for k in ('xy', 'tri', 'area', 'nb', 'p', 'L')})
        mesh.N = len(mesh.xy)
        rain = z['R']
        if rain.shape != (160, 160):
            raise ValueError('The G13 weather grid must use 240 m cells')
        # Same bilinear interpolation as land.cpp::sample. First row is south.
        rain_nodes = map_coordinates(rain, mesh.xy[:, ::-1].T / 240. - .5,
                                     order=1, mode='nearest')
        return SimpleNamespace(
            mesh=mesh, t=float(z['t']), rainN=rain_nodes, expo=z['expo'],
            f={k: z['f_' + k] for k in ('bed', 'sed', 'wtdepth', 'drought',
                                        'floodfreq', 'overbank', 'floodage', 'scar', 'dune')},
            last={k: z['l_' + k] for k in ('ocean', 'mode', 'w', 'Q')})


def baseline(island):
    """Capture the exact production inputs. Neither function's globals change."""
    inputs = {}

    def record(**kwargs):
        inputs.update(kwargs)
        return habitat.succession(**kwargs)

    collect = function_copy(kinds.kinds, habitat=SimpleNamespace(succession=record))
    eco = collect(island, with_habitat=True)[3]
    check(eco, inputs)
    return inputs, eco


def check(eco, inputs):
    """Check all native nodes, including those outside the evaluation window."""
    fractions = [eco[k] for k in COVERS]
    for field in fractions:
        if not np.all(np.isfinite(field)) or field.min() < -1.e-12 or field.max() > 1 + 1.e-12:
            raise ValueError('Invalid habitat fraction')
    np.testing.assert_allclose(sum(fractions), 1., atol=2.e-12, rtol=0.)
    excluded = inputs['water'] | (inputs['submerged'] >= 1)
    if np.any(eco['bare'][excluded] != 1):
        raise ValueError('Vegetation occupies water')


def block(field):
    return field.reshape(384, 3, 384, 3).mean((1, 3))


def gentle(z, w, sea, dx):
    grade = np.hypot(*np.gradient(np.maximum(z, 0.), dx))
    return ((z > 0) & (z < 200) & (w < .05) & (sea <= .5) &
            (grade < np.tan(np.deg2rad(8))))


class Survey:
    """Use validation/grass/diagnose.py, including drainage and sea conventions."""

    def __init__(self, island):
        m, f, last = island.mesh, island.f, island.last
        self.field = Field(m.xy, m.tri, origin=7680., n=1152, dx=20.)
        self.z = self.field(f['bed'] - world.sealevel(island.t))
        self.standing = self.field(np.where(last['mode'] == 1, 0.,
                                            np.maximum(0., last['w'] - f['bed'])))
        self.sea = self.field(last['ocean'] == 1) > .5
        self.low20 = gentle(self.z, self.standing, self.sea, 20.)
        self.low60 = gentle(block(self.z), block(self.standing), block(self.sea), 60.)
        # Transpose the projection to get area weights on original mesh nodes.
        selected = self.low60.repeat(3, 0).repeat(3, 1)
        node = self.field.i[selected]
        a, b = self.field.w[selected].T
        self.weights = np.bincount(node.ravel(), weights=np.c_[a, b, 1-a-b].ravel(),
                                   minlength=m.N) * .0004
        np.testing.assert_allclose(self.weights.sum(), .0036 * self.low60.sum(), atol=1.e-8)
        if not self.weights.sum() or not self.low20.any():
            raise ValueError('These development states must have gentle lowlands')

    def stats(self, cover):
        gr = self.field(cover['grass'])
        g60 = block(gr)
        fractions = {k: float(np.dot(self.weights, cover[k]) / self.weights.sum())
                     for k in COVERS}
        np.testing.assert_allclose(fractions['grass'] * self.weights.sum(),
                                   .0036 * g60[self.low60].sum(), atol=1.e-8)
        return dict(fractions=fractions,
                    grass20=patch(self.low20 & (gr >= .5), 20),
                    grass60=patch(self.low60 & (g60 >= .5), 60),
                    equivalent60_km2=float(.0036 * g60[self.low60].sum()),
                    peak60=float(g60[self.low60].max()))

    def reproduce(self, seed, eco):
        import json
        report = json.loads((ROOT / 'validation' / 'grass' / f'{seed}.json').read_text())
        values = self.stats(eco)
        for key in ('grass20', 'grass60'):
            for a, b in [('km2', 'total_km2'), ('largest_km2', 'largest_km2'), ('patches', 'count')]:
                np.testing.assert_allclose(values[key][a], report[key][b], atol=1.e-9, rtol=0.)
        for name, value in values['fractions'].items():
            np.testing.assert_allclose(value * 100, report['weighted_cover_pct'][name],
                                       atol=1.e-8, rtol=0.)
        np.testing.assert_allclose(
            [values['peak60'], values['equivalent60_km2'], self.weights.sum()],
            [report['grass60_max'], report['grass60_equivalent_km2'], report['gentle']['total_km2']],
            atol=1.e-8, rtol=0.)
        return values


if __name__ == '__main__':
    import resource
    for s in (281115, 321492):
        obj = snapshot(sys.argv[1], s)
        kw, cover = baseline(obj)
        measure = Survey(obj)
        print(s, 'Baseline validated', measure.reproduce(s, cover))
        del obj, kw, cover, measure
        print('Peak RSS', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB', flush=True)
