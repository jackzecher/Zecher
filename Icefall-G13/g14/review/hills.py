"""Median slope of real and model islands after averaging heights over blocks of 60 to 960 m. Read only. Nothing here goes into formation.
Uses the tiles that real_islands.py put into CACHE.   Run:  python hills.py G13_ROOT CACHE OUT.json NAME=FOLDER [NAME=FOLDER ...]
"""
import json, os, sys
from pathlib import Path
import numpy as np
import real_islands
from real_islands import ISLANDS, real

HIGH = {   # second set: high for their size. Point, half width of the window in km, UTM zone. Registered in HILLS.md before measuring.
    'Secretary': (-45.24, 166.93, 14, 32758), 'Resolution': (-45.68, 166.63, 18, 32758), 'Rum': (57.00, -6.34, 12, 32629), 'Moskenesoya': (67.97, 13.00, 24, 32633),
    'Arnoya': (70.13, 20.55, 20, 32634), 'Uloya': (69.83, 20.60, 14, 32634), 'Kagen': (70.00, 20.90, 12, 32634), 'Yakushima': (30.34, 130.51, 18, 32652)}

STEPS = (1, 2, 4, 8, 16); BANDS = dict(all=(0, 1e9), low=(0, 200), middle=(200, 600))


def table(z, land):
    """z: heights on 60 m cells, land: cells of the island. Water inside the island stays in, at its surface."""
    z = np.maximum(z, 0.); r = {}
    for k in STEPS:
        best = []
        for o in range(0, k, max(1, k // 4)):   # several block origins, so that one grid position does not decide
            n = [(m - o) // k for m in z.shape]; cut = lambda a: a[o:o + n[0] * k, o:o + n[1] * k].reshape(n[0], k, n[1], k).mean(axis=(1, 3))
            b, s = cut(z), cut(land.astype(float)); gy, gx = np.gradient(b, 60. * k); a = np.rad2deg(np.arctan(np.hypot(gx, gy))); best.append((b[s >= .9], a[s >= .9]))
        b, a = (np.concatenate(q) for q in zip(*best)); r[60 * k] = {n: (round(float(np.median(a[(b >= u) & (b < v)])), 2) if ((b >= u) & (b < v)).sum() >= 20 else None) for n, (u, v) in BANDS.items()}
    return r


def main(root, cache, target, *runs):
    os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(cache).resolve() / 'numba')); sys.path[:0] = [str(Path(root).resolve() / 'validation')]
    from measure import Field, avg
    R = {}; real_islands.ISLANDS = {**ISLANDS, **HIGH}
    for n in real_islands.ISLANDS:
        z, land, _ = real(n, cache); A, top, edge = float(land.sum() * .0036), float(z[land].max()), int(land[[0, -1]].sum() + land[:, [0, -1]].sum()); R[n] = dict(table(z, land), size=[round(A, 1), round(top), round(top / A ** .5, 1), edge])
        print('%-16s km2 %7.1f  highest %5d m  per km %5.1f  cells on the frame %d' % (n, A, top, top / A ** .5, edge), flush=True)
    M = {}
    for g in runs:
        n, path = g.split('=')
        with np.load(Path(path) / 'stage6.npz') as a:
            b, w, on = a['f_bed'], a['l_w'], a['l_ocean'] != 1; lake = on & (a['l_mode'] == 2); f = Field(a['xy'], a['tri']); bed = f(b); wet = f(lake) > .5; z = avg(np.where(wet, f(np.where(lake, w, b)), bed))
        M[n] = table(z, z > 0)
    for q in BANDS:
        print(q); print('%-16s' % 'block, m', *['%7d' % (60 * k) for k in STEPS], '   60/960')
        for n, d in {**R, **M}.items():
            v = [d[60 * k][q] for k in STEPS]; print('%-16s' % n, *['%7s' % x for x in v], '%9s' % (round(v[0] / v[-1], 2) if v[-1] else None))
    Path(target).write_text(json.dumps(dict(real=R, model=M), indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
