"""How fast does today's low, gentle and steep land rise? Read only.   Run:  python low_uplift.py BUILD G13_ROOT FOLDER_WITH_low-SEED.npz HISTORIES OUT.json SEED [SEED ...]
Rates are means over the last 1.2 million years, read from the fault blocks of the seed. K is how easily the rock erodes at today's surface.
"""
import json, sys
from pathlib import Path
import numpy as np
from hill_ledger import slope

BAND = [(2, 20), (20, 60), (60, 120), (120, 200), (200, 600), (600, 2000), (2, 60)]; RATE = [0, .05, .1, .15, .2, .3, .4, 9]


def rank(a): return np.argsort(np.argsort(a)).astype(float)
def spear(a, b): return float(np.corrcoef(rank(a), rank(b))[0, 1])
def partial(a, b, c): x, y, z = spear(a, b), spear(a, c), spear(b, c); return (x - y * z) / ((1 - y * y) * (1 - z * z)) ** .5
def middle(x, w, p=(.25, .5, .75)): o = np.argsort(x); c = np.cumsum(w[o]) / w.sum(); return [round(float(x[o][np.searchsorted(c, q)]), 3) for q in p]


def main(build, root, folder, saved, target, *seeds):
    sys.path[:0] = [str(Path(build).resolve() / 'engine'), str(Path(root).resolve() / 'validation')]; import world
    from measure import Field, avg
    R = {}
    for seed in seeds:
        z = np.load(f'{folder}/low-{seed}.npz'); xy, tri, A, b, sd = z['xy'], z['tri'], z['area'], z['bed'].astype(float), z['sed'].astype(float); a = slope(xy, tri, b); land = (z['ocean'] == 0) & (b > 0) & (z['mode'] != 2)
        q6 = np.load(f'{saved}/{seed}/stage6.npz'); assert np.array_equal(q6['f_bed'].astype('f4'), z['bed']); W = world.Geology(int(seed)); g = W.at(xy); T = np.linspace(-1.2e6, 0, 241); u = sum(W.rate(g, p, q) for p, q in zip(T, T[1:])) / 240 * 1000; K = q6['l_K']; E = np.linspace(-1.1e7, 0, 1101); whole = sum(W.rate(g, p, q) * (q - p) for p, q in zip(E, E[1:])); r = R[seed] = dict(by_height={}, by_rate={}, check_total_uplift=dict(from_rates_m=round(float(np.median(whole[land]))), carried_by_the_history_m=round(float(np.median(q6['f_cum'][land]))), largest_gap_share=round(float(np.percentile(np.abs(whole - q6['f_cum'])[land] / q6['f_cum'][land].clip(1), 99)), 3)))
        for lo, hi in BAND:
            m = land & (b >= lo) & (b < hi); r['by_height'][f'{lo} to {hi} m'] = dict(km2=round(float(A[m].sum() / 1e6), 2), rate_quartiles_mm_per_year=middle(u[m], A[m]), K_quartiles=middle(K[m], A[m]), slope_median=middle(a[m], A[m])[1])
        for lo, hi in zip(RATE, RATE[1:]):
            m = land & (u >= lo) & (u < hi); s = {}
            for n, c in (('all', m), ('K under 1', m & (K < 1)), ('K 1 to 4', m & (K >= 1) & (K < 4)), ('K over 4', m & (K >= 4))):
                if A[c].sum() > 2e5: s[n] = dict(km2=round(float(A[c].sum() / 1e6), 2), under_8=round(float(100 * A[c & (a < 8)].sum() / A[c].sum()), 1), over_20=round(float(100 * A[c & (a >= 20)].sum() / A[c].sum()), 1), slope_median=middle(a[c], A[c])[1], height_median=round(middle(b[c], A[c])[1]))
            if s: r['by_rate'][f'{lo} to {hi} mm a year'] = s
        f = Field(xy, tri); Z, U, LK, L = (avg(f(q)) for q in (np.maximum(b, 0), u, np.log(K), land.astype(float))); k = 8; n = Z.shape[0] // k; cut = lambda q: q[:n * k, :n * k].reshape(n, k, n, k).mean((1, 3)); Zb, Ub, Kb, Lb = map(cut, (Z, U, LK, L)); gy, gx = np.gradient(Zb, 480.); s = np.hypot(gx, gy); m = Lb > .9
        r['blocks_480m'] = dict(n=int(m.sum()), slope_with_uplift=round(spear(s[m], Ub[m]), 2), slope_with_rock=round(spear(s[m], Kb[m]), 2), uplift_with_rock=round(spear(Ub[m], Kb[m]), 2), slope_with_uplift_at_equal_rock=round(partial(s[m], Ub[m], Kb[m]), 2), slope_with_rock_at_equal_uplift=round(partial(s[m], Kb[m], Ub[m]), 2), height_with_uplift=round(spear(Zb[m], Ub[m]), 2))
        r['cell_m_of_grid'] = 60
        print(seed, r['check_total_uplift']); [print('  ', k, v) for k, v in r['by_height'].items()]; [print('  ', k, v) for k, v in r['by_rate'].items()]; print('  ', r['blocks_480m'])
    Path(target).write_text(json.dumps(R, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
