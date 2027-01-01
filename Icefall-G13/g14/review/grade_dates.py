"""When in stage 1 do river links end a step uphill: all the time, or at a few dates? Reads grade.json of grade_steps.py.
Run:  python grade_dates.py BUILD OUT.json LABEL=GRADE.json [...]
Only steps with at least 1,000 links. sea_change: sea level at the end of the step minus the one before. Groups: thirds of the steps by sea_change, and the step that ends at 2.7 million years ago.
"""
import json, sys
from pathlib import Path
import numpy as np


def main(build, target, *files):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import world; R = {}
    for f in files:
        n, p = f.split('='); r = json.loads(Path(p).read_text()); q = [x for x in r['rows'] if x['links'] >= 1000]; dt = r['step']; yr = np.array([x['year'] for x in q]) ; z = np.array([world.sealevel(t + dt) for t in yr]); dz = z - np.array([world.sealevel(t) for t in yr]); e = np.array([x['end'] for x in q]); c = np.array([x['links_end'] / x['links'] for x in q]); sea = np.array([x['fate']['under_sea'] for x in q])
        last = yr + dt > -2.7e6 - 1; cut = np.quantile(dz[~last], [1 / 3, 2 / 3]); g = lambda m: dict(steps=int(m.sum()), sea_change_m=float(dz[m].mean()), share=float(e[m].mean()), links=float(c[m].mean()), share_under_sea=float(sea[m].mean()))
        o = np.sort(e)[::-1]; R[n] = dict(all=g(np.ones(len(e), bool)), sea_falls=g(~last & (dz <= cut[0])), middle=g(~last & (dz > cut[0]) & (dz < cut[1])), sea_rises=g(~last & (dz >= cut[1])), last_step=g(last), without_last=float(e[~last].mean()), median=float(np.median(e)), part_of_the_sum_in_the_worst_tenth=float(o[:max(1, len(o) // 10)].sum() / o.sum()), rank_of_last_step=int((e > e[last][0]).sum() + 1) if last.any() else None, correlation_with_sea_change=float(np.corrcoef(dz, e)[0, 1]), correlation_with_size_of_change=float(np.corrcoef(abs(dz), e)[0, 1]), by_million_years={str(k): float(e[(yr >= -k * 1e6) & (yr < (1 - k) * 1e6)].mean()) for k in range(8, 2, -1) if ((yr >= -k * 1e6) & (yr < (1 - k) * 1e6)).any()})
        x = R[n]; print('%-14s' % n, 'median %.1f%%, worst tenth holds %.0f%%' % (100 * x['median'], 100 * x['part_of_the_sum_in_the_worst_tenth']), '|', ' | '.join('%s %.1f%% (%+.0f m, under sea %.1f)' % (k, 100 * x[k]['share'], x[k]['sea_change_m'], 100 * x[k]['share_under_sea']) for k in ('sea_falls', 'middle', 'sea_rises', 'last_step')), '| rank', x['rank_of_last_step'], 'of', x['all']['steps'], '| by Myr', {k: round(100 * v, 1) for k, v in x['by_million_years'].items()})
    Path(target).write_text(json.dumps(R, indent=1))


if __name__ == '__main__': main(*sys.argv[1:])
