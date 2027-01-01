"""Gentle lowland by the original rule: dry, below 200 m, slope under 8 degrees. Uses Field, avg and B.angles of validation/measure.py unchanged. Read only.
share60: percent of dry land on 60 m cells in the central 23.04 km. km2_20: area on 20 m cells in 25.6 km. Written after GPT explained its figure on PR #4, with all islands already grown.
Run:  python lowland.py G13_ROOT OUTPUT.json LABEL=FOLDER,FOLDER,... [LABEL=...]
"""
import hashlib, json, os, sys
from pathlib import Path
import numpy as np


def main(root, target, *groups):
    os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(target).resolve().parent / 'numba')); sys.path[:0] = [str(Path(root).resolve() / 'validation')]
    from measure import Field, avg, B

    def island(path):
        with np.load(path) as a:
            b, w, land = a['f_bed'], a['l_w'], a['l_ocean'] != 1; lake = land & (a['l_mode'] == 2); f = Field(a['xy'], a['tri']); bed = f(b); wet = f(lake) > .5
            depth = f(np.where(land & (a['l_mode'] != 1), np.maximum(0., w - b), 0.)); z = avg(np.where(wet, f(np.where(lake, w, b)), bed)); key = hashlib.sha256(b.tobytes()).hexdigest()
        dry = (bed > 0) & (depth < .05); gentle = dry & (bed < 200) & (B.angles(np.maximum(bed, 0.), 20) < 8); d60 = (z > 0) & ~wet[65:-64:3, 65:-64:3]; low = d60 & (z < 200) & (B.angles(np.maximum(z, 0.), 60) < 8)
        return key, dict(share60=float(100 * low.sum() / d60.sum()), km2_60=float(low.sum() * .0036), km2_20=float(gentle.sum() * .0004), dry_km2_20=float(dry.sum() * .0004))

    rep, base = {}, None
    for g in groups:
        name, d = g.split('=', 1); seen = {}
        for x in d.split(','): k, v = island(Path(x) / 'stage6.npz'); seen.setdefault(k, v)
        rows = list(seen.values()); r = {m: [round(float(q([v[m] for v in rows])), 2) for q in (min, np.median, max)] for m in rows[0]}; base = base or r
        rep[name] = dict(islands=len(rows), range=r, separate_from_first={m: bool(r[m][0] > base[m][2] or r[m][2] < base[m][0]) for m in r}, runs=rows); print(name, len(rows), r, rep[name]['separate_from_first'])
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
