"""What each process did stage by stage, for whole islands and for one site. Read only, from the running totals stored in stage1.npz to stage6.npz.
Run:  python stages.py OUT.json NAME=FOLDER [NAME=FOLDER ...]
island: volumes in km3 over the whole domain, land above present sea level. site: metres, mean within 1.2 km of (21.5, 17.4) km. river, slides and ice are net lowering booked by the engine.
"""
import json, sys
import numpy as np


def main(target, *runs):
    rep = {}
    for a in runs:
        n, d = a.split('='); rep[n] = []; p = None
        for s in range(1, 7):
            with np.load(f'{d}/stage{s}.npz') as z: xy, A, g, sed = z['xy'], z['area'], z['f_bed'], z['f_sed']; F = {k: z['f_' + k] for k in ('river', 'slid', 'glac', 'cum')}
            L = g > 0; m = np.hypot(*(xy - [21500, 17400]).T) < 1200; w = A[m] / A[m].sum(); c = {k: np.array([(x * A).sum() / 1e9, (x[m] * w).sum()]) for k, x in F.items()}; q = {k: c[k] - (p[k] if p else 0) for k in c}; p = c
            f = lambda i, r: {k: round(float(q[v][i]), r) for k, v in (('river', 'river'), ('slides', 'slid'), ('ice', 'glac'), ('uplift', 'cum'))}
            rep[n].append(dict(stage=s, island=dict(land_km2=round(float(A[L].sum() / 1e6), 1), mean_land_m=round(float((g * A)[L].sum() / A[L].sum()), 1), highest_m=round(float(g.max()), 1), **f(0, 2)), site=dict(mean_m=round(float((g[m] * w).sum()), 1), lowest_rock_m=round(float((g - sed)[m].min()), 1), **f(1, 1))))
        print('%-12s' % n, ' | '.join('%d land %.1f river %.1f; site %.0f river %.0f' % (r['stage'], r['island']['land_km2'], r['island']['river'], r['site']['mean_m'], r['site']['river']) for r in rep[n][:3]), '| 6 land %.1f' % rep[n][5]['island']['land_km2'])
    open(target, 'w').write(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
