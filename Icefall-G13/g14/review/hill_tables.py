"""Tables from hill_ledger.py.   Run:  python hill_tables.py OUT.json LEDGER.json [LEDGER.json ...]
Rates are mm a year, averaged over area and time of the class. lowered and raised: gross, process by process. left: what left the class, lowered minus raised, uplift not counted. rock: rock turned to soil or carried off.
kind: slopes = under 0.1 km2 of drainage without ice, channels = from 0.1 km2 without ice, ice = over 5 m of ice, all = all land.
"""
import json, sys
from pathlib import Path
import numpy as np

CLASS = ['0-5', '5-15', '15-35', '35-50', '50+']; KIND = dict(slopes=[0], channels=[2], ice=[1, 3], all=[0, 1, 2, 3]); REST = ('between',)


def main(out, *files):
    rep = {}
    for p in files:
        z = json.loads(Path(p).read_text()); R = rep[str(z['seed'])] = dict(stages=[], flux=[])
        for n, s in enumerate(z['stages'], 1):
            T = (s['to_year'] - s['from_year']); at = np.array(s['area_years_m2'][:20]).reshape(5, 4); e = dict(stage=n, years=[round(s['from_year']), round(s['to_year'])], grid_m=s['pitch'], same_as_saved=s['same_as_saved'], closure_m=s['closure_m'], closure_m3=s['closure_m3'], step={}, sorted_by={})
            P = {k: {w: np.array(x[w][:20]).reshape(5, 4) for w in x} for k, x in s['step'].items()}; proc = [k for k in P if k != 'uplift']
            for kind, c in KIND.items():
                for i, name in enumerate(CLASS):
                    a = at[i, c].sum()
                    if a / T < 1e4: continue   # under 0.01 km2 on average
                    f = lambda k, w: float(P[k][w][i, c].sum() / a * 1e3); d = {k: -f(k, 'down') for k in proc}; u = {k: f(k, 'up') for k in proc}; r = {k: -f(k, 'rock') for k in proc}; tr = sum(r.values())
                    e['step'].setdefault(kind, {})[name] = dict(mean_km2=round(a / T / 1e6, 2), uplift=round(f('uplift', 'up') + f('uplift', 'down'), 4), lowered=round(sum(d.values()), 4), raised=round(sum(u.values()), 4), left=round(sum(d.values()) - sum(u.values()), 4), rock=round(tr, 4),
                        rock_share={k: round(x / tr, 3) for k, x in r.items() if abs(x / tr) >= .005}, lowered_by={k: round(x, 4) for k, x in d.items() if x >= 5e-4}, raised_by={k: round(x, 4) for k, x in u.items() if x >= 5e-4})
            for w in ('start', 'end'):
                A = np.array(s[w]['km2']); q = {k: -np.array(x) / 1e6 / np.maximum(A, 1e-9) / T * 1e3 for k, x in s[w]['net_bed_m3'].items() if k != 'uplift'}; r = {k: -np.array(x) / 1e6 / np.maximum(A, 1e-9) / T * 1e3 for k, x in s[w]['net_rock_m3'].items() if k != 'uplift'}
                e['sorted_by'][w] = {name: dict(km2=round(float(A[i]), 2), left=round(float(sum(x[i] for x in q.values())), 4), rock=round(float(sum(x[i] for x in r.values())), 4), rock_share={k: round(float(x[i] / max(sum(y[i] for y in r.values()), 1e-12)), 3) for k, x in r.items() if abs(x[i]) > .005 * abs(sum(y[i] for y in r.values()))}) for i, name in enumerate(CLASS) if A[i] > .01}
            M = np.array(s['km2_from_start_class_to_end_class']); e['stays_in_class_percent'] = {name: round(float(100 * M[i, i] / M[i].sum()), 1) for i, name in enumerate(CLASS) if M[i].sum() > .01}; e['end_class_came_from_percent'] = {name: dict(zip(CLASS + ['sea'], (100 * M[:, i] / M[:, i].sum()).round(1).tolist())) for i, name in enumerate(CLASS) if M[:, i].sum() > .01}
            R['stages'].append(e)
        F = np.array(z['flux'])
        for n in sorted(set(F[:, 0])):
            for c in range(5):
                m = F[(F[:, 0] == n) & (F[:, 2] == c)]
                if len(m): w = m[:, 3]; a = (m[:, 4:10] * w[:, None]).sum(0) / w.sum(); R['flux'].append(dict(stage=int(n), cls=CLASS[c], samples=len(m), Dc_m2_per_ka=round(a[0] * 1e3, 2), Dc_range=[round(x * 1e3, 2) for x in (m[:, 4].min(), m[:, 4].max())], q_m2_per_ka=round(a[1] * 1e3, 3), q_if_soil_never_short=round(a[2] * 1e3, 3), cut_percent=round(100 * (1 - a[1] / a[2]), 1), soil_m=round(a[3], 3), D_that_gives_q=round(a[1] / a[4] * 1e3, 2)))
        R.update(worst_step_closure_m3=z['worst_step_closure_m3'], creep_repeat_difference_m=z['creep_repeat_difference_m'], seconds=z['seconds'])
        for e in R['stages']:
            print('\n', z['seed'], 'stage', e['stage'], e['years'], 'same', e['same_as_saved'], '| slopes without ice')
            for name, x in e['step'].get('slopes', {}).items(): print('  %-6s %6.1f km2 up %.3f left %.3f low %.3f raise %.3f rock %.4f |' % (name, x['mean_km2'], x['uplift'], x['left'], x['lowered'], x['raised'], x['rock']), ' '.join('%s %.0f' % (k, 100 * v) for k, v in sorted(x['rock_share'].items(), key=lambda t: -abs(t[1]))[:5]), '|', ' '.join('%s %.3f' % (k, v) for k, v in sorted(x['lowered_by'].items(), key=lambda t: -t[1])[:5]))
            print('  stays', e['stays_in_class_percent']); print('  rock by start', {k: (v['km2'], v['rock']) for k, v in e['sorted_by']['start'].items()}); print('  rock by end  ', {k: (v['km2'], v['rock']) for k, v in e['sorted_by']['end'].items()})
        for x in R['flux']: print('  flux', *x.values())
    Path(out).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
