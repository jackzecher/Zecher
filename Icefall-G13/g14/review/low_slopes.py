"""Where does gentle lowland go? Same rule and same routines as lowland.py (dry, below 200 m, 60 m cells), but split by slope and compared place by place. Read only.
Run:  python low_slopes.py G13_ROOT OUT.json STANDARD NEW [OTHER_STANDARD]      folders with stage6.npz of one seed. OTHER_STANDARD, a rounding variant, shows how much of the change is chance.
classes: km2 of dry ground below 200 m by slope in degrees. lost: cells that are gentle in STANDARD and not in NEW, and what they are in NEW. loose: mean loose cover in STANDARD and NEW on those cells.
"""
import json, os, sys
from pathlib import Path
import numpy as np

EDGE = (0, 2, 4, 6, 8, 12, 20, 91)


def main(root, target, *runs):
    os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(target).resolve().parent / 'numba')); sys.path[:0] = [str(Path(root).resolve() / 'validation')]
    from measure import Field, avg, B

    def island(path):
        with np.load(Path(path) / 'stage6.npz') as a:
            b, w, s, land = a['f_bed'], a['l_w'], a['f_sed'], a['l_ocean'] != 1; lake = land & (a['l_mode'] == 2); f = Field(a['xy'], a['tri']); bed = f(b); wet = f(lake) > .5; z = avg(np.where(wet, f(np.where(lake, w, b)), bed)); sed = avg(f(s))
        d = (z > 0) & ~wet[65:-64:3, 65:-64:3]; return z, d, B.angles(np.maximum(z, 0.), 60), sed

    I = [island(r) for r in runs]; rep = dict(edges=EDGE, runs=runs); km = lambda m: round(float(m.sum() * .0036), 2); names = ['standard', 'new', 'other standard']
    rep['classes_km2'] = {n: [km(d & (z < 200) & (a >= u) & (a < v)) for u, v in zip(EDGE, EDGE[1:])] for n, (z, d, a, s) in zip(names, I)}
    for n, k in list(zip(names, range(len(I))))[1:]:
        z0, d0, a0, s0 = I[0]; z, d, a, s = I[k]; g0, g = d0 & (z0 < 200) & (a0 < 8), d & (z < 200) & (a < 8); lost = g0 & ~g; x = lost & d & (z < 200)
        rep[n + ' against standard'] = dict(gentle_standard=km(g0), gentle=km(g), kept=km(g0 & g), lost=km(lost), gained=km(g & ~g0), lost_now_sea_or_lake=km(lost & ~d), lost_now_over_200m=km(lost & d & (z >= 200)), lost_now_steeper=km(x), steeper_to_12=km(x & (a < 12)), steeper_to_20=km(x & (a >= 12) & (a < 20)), steeper_over_20=km(x & (a >= 20)),
            median_slope_before=round(float(np.median(a0[x])), 1), median_slope_after=round(float(np.median(a[x])), 1), mean_loose_before=round(float(s0[x].mean()), 2), mean_loose_after=round(float(s[x].mean()), 2), mean_height_change=round(float((z - z0)[x].mean()), 1))
    for k, v in rep.items(): print(k, v)
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
