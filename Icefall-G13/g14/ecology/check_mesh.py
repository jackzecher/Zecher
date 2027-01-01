"""Independent refinement trial on irregular triangular groundwater meshes."""
import os
import json
from pathlib import Path
import argparse

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy.spatial import Delaunay
from scipy.sparse import coo_matrix

from aquifer import Network, equilibrium
from test_aquifer import profile


def grid(n, axis, conductance_floor):
    """Jitter interior test points. The prescribed head is independent of y."""
    length = 100.
    x, y = np.meshgrid(np.arange(n+1), np.arange(n+1))
    xy = np.column_stack((x.ravel(), y.ravel())).astype(float)
    inner = np.all((xy > 0) & (xy < n), axis=1)
    fixed = np.random.default_rng(14740)  # fixture only
    xy[inner] += fixed.uniform(-.23, .23, size=(int(inner.sum()), 2))
    xy *= length/n
    triangles = Delaunay(xy).simplices
    i, j, k = triangles.T
    a, b = xy[j]-xy[i], xy[k]-xy[i]
    cross = abs(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0])
    if np.any(cross <= 1.e-8):
        raise ValueError('Degenerate test triangle')
    area = np.bincount(triangles.ravel(), np.repeat(cross/6, 3), len(xy))
    # Reproduce the actual clipped cotangent face geometry.
    row, col, val = [], [], []
    for r, s, t in ((i, j, k), (j, k, i), (k, i, j)):
        dot = np.sum((xy[r]-xy[t])*(xy[s]-xy[t]), axis=1)
        row += [r, s]
        col += [s, r]
        val += [.5*dot/cross, .5*dot/cross]
    f = coo_matrix((np.concatenate(val), (np.concatenate(row), np.concatenate(col))),
                   shape=(len(xy), len(xy))).tocsr()
    f.sort_indices()
    # Symmetrize floating point addition of duplicate contributions and
    # include weak connections on cocircular triangles, as in the native mesh.
    data = np.maximum(f.data, conductance_floor)
    f.data[:] = data
    f = ((f + f.T) * .5).tocsr()
    f.sort_indices()
    xx = xy[:, axis]
    sink = np.isclose(xx, length)
    recharge, top, stage, decay, trans = .05, 10., 8.5, 2., 1000.
    # Source on the drain's own dual area discharges directly there.
    net = Network(f.indptr, f.indices, f.data, np.where(sink, stage, top),
                  np.full(len(xy), trans), np.full(len(xy), decay),
                  recharge*area, 3*sink.astype('u1'))
    analytic = top + decay * np.log(np.exp((stage-top)/decay) +
                                   recharge*(length**2 - xx**2)/(2*decay*trans))
    dep, _, report = equilibrium(net, max_steps=100000, tolerance=1.e-10)
    err = (net.bed-dep) - analytic
    np.testing.assert_allclose(report['exports_m3yr']['channel'], recharge*length**2,
                               rtol=1.e-8, atol=1.e-9)
    return dict(cells_per_axis=n, flow_axis=axis, face_floor=conductance_floor,
                max_error_m=float(np.max(abs(err))),
                rms_error_m=float(np.sqrt(np.average(err**2, weights=area))),
                closure=report['closure'], iterations=report['iterations'])


def check():
    out = dict(section=[], irregular=[])
    for n in (8, 16, 32):
        err, report = profile(n)
        out['section'].append(dict(intervals=n, max_error_m=err, closure=report['closure']))
    for floor in (.02, 1.e-12):
        for axis in (0, 1):
            for n in (6, 12, 24):
                out['irregular'].append(grid(n, axis, floor))
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    folder = p.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    data = check()
    (folder/'groundwater-mesh.json').write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    for record in data['irregular']:
        print(record)
