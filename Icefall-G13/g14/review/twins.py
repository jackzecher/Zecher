"""Does an engine change alter the finished island more than rounding does? Read only.

A seed grows a different island after any change at all, even one in the last digit, so one before-and-after pair proves nothing. Each
engine is therefore run several times with the same code and seed but different compiler flags, which changes only rounding. A measure
counts as changed only when the two groups do not overlap at all. With n and m distinct runs, two groups from the same distribution
separate like that by chance with probability 2 / C(n+m, n) for each measure.

The measures and the rule were fixed on 2027-01-01 before any run with the change had finished. All come from native nodes of
stage6.npz, weighted by node area, over land (not ocean). No measure is a target.
Run:  python twins.py OUTPUT.json BEFORE_FOLDER... -- AFTER_FOLDER...        folders hold stage6.npz
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np

YEAR = 31557600.


def island(path):
    with np.load(path) as f: z = {k: f[k] for k in ('area', 'xy', 'f_bed', 'f_sed', 'f_cum', 'l_ocean', 'l_w', 'l_rec', 'l_len', 'l_ord', 'l_Q', 'seed', 'p', 'nb', 'L')}
    A, bed, land, rec = z['area'], z['f_bed'], z['l_ocean'] == 0, z['l_rec']; a = A[land]; tot = a.sum(); n = len(A); i = np.arange(n)
    def quant(x, q):
        o = np.argsort(x); c = np.cumsum(a[o]); return float(x[o][np.searchsorted(c, q * c[-1])])
    drop = (bed[np.repeat(i, np.diff(z['p']))] - bed[z['nb']]) / z['L']
    slope = np.zeros(n); np.maximum.at(slope, np.repeat(i, np.diff(z['p'])), drop); steep = np.degrees(np.arctan(slope))[land]
    depth = (z['l_w'] - bed)[land]; h = bed[land]; sed = z['f_sed'][land]; q = z['l_Q'] / YEAR
    outlet = i.copy()                                                     # first ocean node, or the node where the route ends
    while True:
        new = np.where(land[outlet], rec[outlet], outlet)
        if (new == outlet).all(): break
        outlet = new
    basin = np.sort(np.bincount(outlet[land], a, n))[::-1]; basin = basin[basin > 0]
    river = lambda m3s: float(z['l_len'][land & (q > m3s)].sum() / 1000)
    share = lambda m: float(100 * a[m].sum() / tot)
    return dict(land_km2=float(tot / 1e6), highest_m=float(h.max()), mean_height_m=float((a * h).sum() / tot), median_height_m=quant(h, .5),
                land_below_30m_pct=share(h < 30), land_above_600m_pct=share(h > 600), median_slope_deg=quant(steep, .5), land_over_35deg_pct=share(steep > 35), land_over_50deg_pct=share(steep > 50), flat_under_2deg_pct=share(steep < 2),
                lake_km2=float(a[depth > .05].sum() / 1e6), deep_lake_km2=float(a[depth > 3].sum() / 1e6), lake_volume_million_m3=float((a * np.maximum(depth, 0)).sum() / 1e6), deepest_lake_m=float(depth.max()),
                mean_loose_m=float((a * sed).sum() / tot), loose_over_5m_pct=share(sed > 5), bare_under_5cm_pct=share(sed < .05),
                largest_basin_km2=float(basin[0] / 1e6), basins_for_half_the_land=int(np.searchsorted(np.cumsum(basin), tot / 2) + 1), river_km_over_0p1=river(.1), river_km_over_0p5=river(.5), largest_flow_m3s=float(q[land].max()))


def main(target, folders):
    k = folders.index('--'); groups = dict(before=folders[:k], after=folders[k + 1:]); runs = {}; seen = {}
    for g, names in groups.items():
        runs[g] = {}
        for d in names:
            f = Path(d) / 'stage6.npz'
            with np.load(f) as z: bed = hashlib.sha256(z['f_bed'].tobytes()).hexdigest()
            label = '/'.join(Path(d).parts[-2:])
            if bed in seen: print('same island, counted once:', label, '=', seen[bed]); continue
            seen[bed] = label; runs[g][label] = dict(island(f), bed_sha256=bed)
    n, m = len(runs['before']), len(runs['after']); rows = {}
    for key in next(iter(runs['before'].values())):
        if key == 'bed_sha256': continue
        x, y = [np.array([r[key] for r in runs[g].values()], float) for g in ('before', 'after')]
        rows[key] = dict(before=[float(x.min()), float(np.median(x)), float(x.max())], after=[float(y.min()), float(np.median(y)), float(y.max())], separate=bool(x.max() < y.min() or y.max() < x.min()))
    rep = dict(runs_before=n, runs_after=m, chance_of_separating_per_measure=2 / math.comb(n + m, n), measures=rows, runs=runs)
    print(f"{n} before, {m} after, chance per measure {rep['chance_of_separating_per_measure']:.4f}")
    for key, r in rows.items(): print(f"{key:26s} {r['before'][0]:9.2f} {r['before'][1]:9.2f} {r['before'][2]:9.2f} | {r['after'][0]:9.2f} {r['after'][1]:9.2f} {r['after'][2]:9.2f} {'SEPARATE' if r['separate'] else ''}")
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
