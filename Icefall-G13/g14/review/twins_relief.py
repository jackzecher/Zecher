"""The same test as twins.py, for two relief measures from g14/relief on codex/g14-formation (019b841). Read only.

Both use that study's own functions on the 60 m surface projected from stage6.npz exactly as its mesh_check.py does:
  T/L at 120 m      median relief across the slope divided by median relief along it, per slope band
  rise by 240 m     median fraction of the 720 m valley rise reached 240 m from the low point, sections above 60 m with two sides,
                    for every section and after thinning to 1,440 m
Registered on PR #4 on 2027-01-01 before any run with the change had finished. No measure is a target.
Run:  python twins_relief.py G13_ROOT OUTPUT.json BEFORE_FOLDER... -- AFTER_FOLDER...      G13_ROOT is a checkout that has g14/relief
"""
import hashlib, json, math, os, sys
from pathlib import Path
import numpy as np


def main(root, target, folders):
    root = Path(root).resolve(); os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(target).resolve().parent / 'numba'))
    sys.path[:0] = [str(root / 'g14/relief'), str(root / 'validation')]
    import directional, valleys
    from measure import Field, avg
    from reference.benchmark import evaluate

    def island(path):
        with np.load(path) as a:
            b = a['f_bed']; wet = (a['l_ocean'] != 1) & (a['l_mode'] == 2); f = Field(a['xy'], a['tri'])
            z = avg(np.where(f(wet) > .5, f(np.where(wet, a['l_w'], b)), f(b)))
        z = np.maximum(0., z); out = {}
        for r in directional.field_stats(z, 'x'):
            if r['view'] == 'native' and r['band_deg'] != '50-70': out[f"across_over_along_{r['band_deg']}deg"] = r.get('T_over_L_120')
        sec = evaluate.macro(z)[1]; rc, _, _, v, ok, err = valleys.profiles(z, sec); ids = np.flatnonzero(ok & (sec[:, 2] > 60)); thin = valleys.separated(rc, ids)
        for name, k in (('rise_by_240m_pct', ids), ('rise_by_240m_thinned_pct', thin)): out[name] = float(100 * np.median(v['relative_rise_240'][k])) if len(k) >= 10 else None
        return dict(out, sections=len(ids), sections_thinned=len(thin))

    k = folders.index('--'); runs, seen = {}, {}
    for g, names in (('before', folders[:k]), ('after', folders[k + 1:])):
        runs[g] = {}
        for d in names:
            f = Path(d) / 'stage6.npz'; label = '/'.join(Path(d).parts[-2:])
            with np.load(f) as z: bed = hashlib.sha256(z['f_bed'].tobytes()).hexdigest()
            if bed in seen: print('same island, counted once:', label, '=', seen[bed]); continue
            seen[bed] = label; runs[g][label] = island(f)
    n, m = len(runs['before']), len(runs['after']); rows = {}
    print(f'{n} before, {m} after')
    for key in next(iter(runs['before'].values())):
        x, y = [[r[key] for r in runs[g].values() if r[key] is not None] for g in ('before', 'after')]
        if not x or not y: continue
        rows[key] = dict(before=[min(x), float(np.median(x)), max(x)], after=[min(y), float(np.median(y)), max(y)], n=[len(x), len(y)], separate=bool(max(x) < min(y) or max(y) < min(x)))
        r = rows[key]; print(f"{key:28s} {r['before'][0]:8.3f} {r['before'][1]:8.3f} {r['before'][2]:8.3f} | {r['after'][0]:8.3f} {r['after'][1]:8.3f} {r['after'][2]:8.3f} {'SEPARATE' if r['separate'] else ''}")
    Path(target).write_text(json.dumps(dict(runs_before=n, runs_after=m, chance_of_separating_per_measure=2 / math.comb(n + m, n), measures=rows, runs=runs), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
