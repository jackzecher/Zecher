"""Collects stage 1 runs of steps.py into one table, with sediment account, shore under attack and scores. Read only.
Run:  python shore_table.py BUILD OUT.json FOLDER NAME [NAME ...]      FOLDER holds NAME-SEED with run.json and stage1.npz. Runs that are not there yet are left out.
Rock and ground in km3 over the whole model area. Scores count from the sea level of 2.7 million years ago, 78 m below today, as in EARLY_STEPS.md.
account: uplift + loose ground at the end is not comparable, so it lists what left the model (exported) and what loose ground lies above and below the sea of that date.
"""
import json, sys
from pathlib import Path
import numpy as np


def main(build, target, folder, *names):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import world; from early_table import score; sea = world.sealevel(-2.7e6); R = {}
    for seed in ('281115', '321492'):
        for n in names:
            d = Path(folder) / f'{n}-{seed}'
            if not (d / 'run.json').exists() or not (d / 'stage1.npz').exists(): continue
            j = json.loads((d / 'run.json').read_text()); m = j['movers']; x = score(d / 'stage1.npz', sea); q = dict(step=j['step'], steps=j['steps'], seconds=j['seconds'], error=j['worst_mass_error'])
            with np.load(d / 'stage1.npz') as z: A, b, s, led = z['area'], z['f_bed'], z['f_sed'], z['led']
            q.update(waves_rock=m['coast13']['rock_removed'], soil_rock=m['creep']['rock_removed'], rivers_rock=m['fluvial13']['rock_removed'] + m['lateral']['rock_removed'], slides_rock=m['slides']['rock_removed'] + m['chutes']['rock_removed'], all_rock=sum(v['rock_removed'] for v in m.values()),
                waves_lowered=m['coast13']['lowered'], sand_moved=m['spread_pc']['lowered'], exported=float(led[:, 4].sum() / 1e9), loose_above_sea=float((s * A)[b > sea].sum() / 1e9), loose_below_sea=float((s * A)[b <= sea].sum() / 1e9), rock_above_sea=float((np.maximum(b - sea, 0) * A).sum() / 1e9))
            q.update({k: x[k] for k in ('mean_height_m', 'land_km2', 'gentle_km2', 'loose_mean_m', 'bare_pct')}); q['turns'] = j.get('turns'); R.setdefault(seed, {})[n] = q
    Path(target).write_text(json.dumps(R, indent=1)); return R


def show(R, base):
    K = ('waves_rock', 'soil_rock', 'rivers_rock', 'all_rock', 'exported', 'loose_above_sea', 'loose_below_sea', 'sand_moved', 'rock_above_sea', 'mean_height_m', 'land_km2', 'gentle_km2', 'bare_pct', 'seconds')
    for s, r in R.items():
        print(s, 'minus', base); print('%-16s' % '' + ''.join('%10s' % k[:9] for k in K))
        for n, q in r.items(): print('%-16s' % n + ''.join('%10.1f' % (q[k] if n == base or k == 'seconds' else q[k] - r[base][k]) for k in K) + '  %.0e' % q['error'] + ('  ' + ' '.join('%s %.4g' % (k[:9], v) for k, v in q['turns'].items() if isinstance(v, float)) if q['turns'] else ''))


if __name__ == '__main__': show(main(*sys.argv[1:]), sys.argv[4])
