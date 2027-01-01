"""Cliffs, lowlands, steep streams, outlet supply and run time for several groups of finished islands. Read only. Companion to twins.py and twins_relief.py.

Fixed before any F2 island was grown. Node values are weighted by node area over land. Slope is the steepest drop to a neighbour. Flow is the annual mean in l_Q.
  steep_link_*       links carrying 30 L/s or more that drop that far in one step, per 1,000 such links
  stream_steep_pct   share of stream length with grade 0.5 or more, 0.25 to 2 km2 upstream, on 60 m cells: observe() of g14/escarpment/terrain.py, unchanged
  formation_s        wall time of the history as recorded by run.py, which is a running total. Four runs shared the machine unless stated otherwise
A group is marked against the first one when the two do not overlap at all. Identical islands count once. No measure is a target.
Run:  python fabric_extra.py G13_ROOT OUTPUT.json LABEL=FOLDER,FOLDER... LABEL=FOLDER,...        G13_ROOT is a checkout that has g14/escarpment
"""
import hashlib, json, math, os, sys
from pathlib import Path
import numpy as np

YEAR = 31557600.


def main(root, target, *jobs):
    root = Path(root).resolve(); os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(target).resolve().parent / 'numba')); sys.path[:0] = [str(root / 'g14/escarpment'), str(root / 'validation')]
    from measure import Field, avg
    from terrain import observe

    def island(d):
        with np.load(d / 'stage6.npz') as f: z = {k: f[k] for k in ('xy', 'tri', 'area', 'f_bed', 'f_sed', 'l_ocean', 'l_w', 'l_mode', 'l_rec', 'l_len', 'l_Q', 'p', 'nb', 'L')}
        land = z['l_ocean'] == 0; A, bed, rec, q = z['area'], z['f_bed'], z['l_rec'], z['l_Q'] / YEAR; n = len(A); i = np.arange(n); src = np.repeat(i, np.diff(z['p']))
        slope = np.zeros(n); np.maximum.at(slope, src, (bed[src] - bed[z['nb']]) / z['L']); deg = np.degrees(np.arctan(slope)); tot = A[land].sum()
        mouth = land & ~land[rec]; flow = np.sort(q[mouth])[::-1]; big = land & (q >= .03) & (rec != i); drop = (bed - bed[rec])[big]
        f = Field(z['xy'], z['tri']); wet = (z['l_mode'] == 2) & land; grid = avg(np.where(f(wet.astype(float)) > .5, f(np.where(wet, z['l_w'], bed)), f(bed))); s = observe(grid)['bins']['small']
        t = json.loads((d / 'timing.json').read_text()); low = land & (bed < 60) & (deg < 5)
        return dict(land_over_60deg_pct=float(100 * A[land & (deg > 60)].sum() / tot), cliffs_over_50deg_below_100m_km2=float(A[land & (deg > 50) & (bed < 100)].sum() / 1e6),
                    gentle_lowland_km2=float(A[low].sum() / 1e6), gentle_lowland_over_1m_loose_km2=float(A[low & (z['f_sed'] > 1)].sum() / 1e6), loose_volume_million_m3=float((A * z['f_sed'])[land].sum() / 1e6),
                    steep_link_10m=float(1000 * (drop >= 10).mean()), steep_link_30m=float(1000 * (drop >= 30).mean()), stream_steep_pct=100 * s['steep']['by_length'], stream_grade_p90=s['outgoing'][1],
                    outlets_over_30lps=int((flow >= .03).sum()), outlets_over_100lps=int((flow >= .1).sum()), flow_to_sea_m3s=float(flow.sum()), five_largest_outlets_pct=float(100 * flow[:5].sum() / flow.sum()),
                    formation_s=float(max(x['wall_s'] for x in t['stages'])))

    rep, seen = dict(groups={}), {}
    for job in jobs:
        name, folders = job.split('=', 1); rep['groups'][name] = {}
        for d in map(Path, folders.split(',')):
            with np.load(d / 'stage6.npz') as f: bed = hashlib.sha256(f['f_bed'].tobytes()).hexdigest()
            if bed in seen: print('same island, counted once:', name, d.parent.name, '=', seen[bed]); continue
            seen[bed] = f'{name} {d.parent.name}'; rep['groups'][name][d.parent.name] = dict(island(d), bed_sha256=bed)
    first = next(iter(rep['groups'])); rep['table'] = {}; print('runs', {k: len(v) for k, v in rep['groups'].items()}, 'chance per measure', {k: round(2 / math.comb(len(v) + len(rep['groups'][first]), len(v)), 4) for k, v in rep['groups'].items() if k != first})
    for m in [k for k in next(iter(rep['groups'][first].values())) if k != 'bed_sha256']:
        v = {g: [r[m] for r in runs.values()] for g, runs in rep['groups'].items()}; x = v[first]
        rep['table'][m] = {g: dict(range=[min(y), float(np.median(y)), max(y)], separate=g != first and (max(y) < min(x) or min(y) > max(x))) for g, y in v.items()}
        print(f'{m:34s}', '  '.join(f"{g}: {min(y):.3g}/{np.median(y):.4g}/{max(y):.3g}{' SEP' if rep['table'][m][g]['separate'] else ''}" for g, y in v.items()))
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
