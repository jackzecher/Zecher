"""Scores histories at the end of stages 1, 3 and 6 and pairs them. Read only.   Run:  python early_table.py BUILD OUT.json LABEL=FOLDER_WITH_SEEDS [...]   SEEDS 281115 and 321492
All measures use native nodes, weighted by area, over ground above the sea level of that date. Ground under standing water is not land.
gentle: under 8 degrees and below 200 m above the sea of that date. bare: under 5 cm loose. closure_sediment: largest relative mass error of any step, from the run log. closure_water: rain and springs reaching the routing against what arrives at the sea and in sinks.
"""
import json, re, sys
from pathlib import Path
import numpy as np
from hill_ledger import slope

DATE = {1: -2.7e6, 3: -2e5, 6: 0.}


def score(p, sea):
    with np.load(p) as z: xy, tri, A, b, s, Q, run, rec, oc, mode = (z[k] for k in ('xy', 'tri', 'area', 'f_bed', 'f_sed', 'l_Q', 'l_run', 'l_rec', 'l_ocean', 'l_mode'))
    h = b - sea; land = (h > 0) & (oc == 0) & (mode != 2); a = slope(xy, tri, b); T = A[land].sum(); mean = lambda q: float((q * A)[land].sum() / T); km = lambda c: float(A[land & c].sum() / 1e6)
    dry = oc == 0; me = np.arange(len(b)); out = dry & ((rec == me) | (rec < 0) | (oc[np.maximum(rec, 0)] == 1)); got, given = float(Q[out].sum()), float((run * A)[dry].sum())
    return dict(land_km2=T / 1e6, mean_height_m=mean(h), above_600_km2=km(h > 600), gentle_km2=km((a < 8) & (h < 200)), lowland_km2=km(h < 200), loose_mean_m=mean(s), loose_Mm3=float((s * A)[land].sum() / 1e6), bare_pct=100 * km(s < .05) / (T / 1e6), lake_km2=float(A[(h > 0) & (oc == 0) & (mode == 2)].sum() / 1e6), water_out=got, water_in=given)


def main(build, target, *runs):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import world; R = {}
    for g in runs:
        n, folder = g.split('=')
        for seed in ('281115', '321492'):
            d = Path(folder) / seed; r = R.setdefault(seed, {})[n] = {f'stage{k}': score(d / f'stage{k}.npz', world.sealevel(t)) for k, t in DATE.items() if (d / f'stage{k}.npz').exists()}
            j = json.loads((d / 'timing.json').read_text()); r['seconds'] = round(j['stages'][-1]['wall_s']); r['cpu_seconds'] = round(j['stages'][-1]['cpu_s'])
            r['closure_sediment'] = max(abs(float(x)) for x in re.findall(r'err/thr (\S+)', (d / 'run.log').read_text()))
    Path(target).write_text(json.dumps(R, indent=1)); return R


def show(R, pairs):
    for seed, r in R.items():
        for k in DATE:
            k = f'stage{k}'; print(seed, k); names = [n for n in r if k in r[n]]; print(' ' * 18 + ''.join('%13s' % n for n in names) + ''.join('%22s' % f'{a}-{b}' for a, b in pairs))
            for m in next(iter(r.values()))[k]: print('  %-16s' % m + ''.join('%13.2f' % r[n][k][m] for n in names) + ''.join('%+22.2f' % (r[a][k][m] - r[b][k][m]) if a in r and b in r else '' for a, b in pairs))
        print('  seconds, cpu, sediment closure', {n: (q['seconds'], q['cpu_seconds'], q['closure_sediment']) for n, q in r.items()})


if __name__ == '__main__':
    R = main(*sys.argv[1:]); have = next(iter(R.values())); show(R, [(a, b) for a, b in (('half', 'std'), ('early', 'std'), ('early2', 'std2'), ('std2', 'std')) if a in have and b in have])
