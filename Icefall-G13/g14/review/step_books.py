"""Where and when do two step lengths part? Compares the running books of steps.py. Read only.
Run:  python step_books.py OUT.json FOLDER SEED FULL=run,run,... NAME=run[,run ...] [...]      each run is FOLDER/run-SEED/run.json, the first of FULL is the reference, all of FULL give the spread of draws
First departure: first common date at which land area or mean height above 0 m differs by more than twice the range of the draws, and still does at the next date.
Books in km3 over the whole model area since the start: rock (taken), lowered, raised. gross = lowered + raised.
"""
import json, sys
from pathlib import Path


def main(target, folder, seed, full, *groups):
    get = lambda n: json.loads((Path(folder) / f'{n}-{seed}' / 'run.json').read_text()); names = full.split('=')[1].split(','); D = [get(n) for n in names]; ref = D[0]; T = lambda r: {round(x[0]): x[1:] for x in r['trace_year_land_mean_max']}; base = [T(d) for d in D]; dates = sorted(base[0]); R = dict(seed=seed, reference=names[0], groups={})
    for g in groups:
        n, runs = g.split('='); out = R['groups'][n] = {}
        for run in runs.split(','):
            r = get(run); t = T(r); o = out[run] = dict(steps=r['steps'], seconds=r['seconds'], worst_mass_error=r['worst_mass_error'], final={k: round(r[k] - ref[k], 3) for k in ('land_km2', 'mean_height', 'loose_on_land_km3', 'loose_km3')}, first_departure={}, by_date=[])
            for i, m in enumerate(('land_km2', 'mean_height_m')):
                off = [abs(t[y][i] - base[0][y][i]) > 2 * (max(b[y][i] for b in base) - min(b[y][i] for b in base)) and abs(t[y][i] - base[0][y][i]) > 0 for y in dates]; o['first_departure'][m] = next((dates[j] for j in range(len(dates) - 1) if off[j] and off[j + 1]), None)
            for y in dates: o['by_date'].append(dict(year=y, land=round(t[y][0] - base[0][y][0], 2), mean_height=round(t[y][1] - base[0][y][1], 1), draws_land=round(max(b[y][0] for b in base) - min(b[y][0] for b in base), 2), draws_height=round(max(b[y][1] for b in base) - min(b[y][1] for b in base), 1)))
            if 'common_times' in r and 'common_times' in ref:
                B = {round(c['year']): c for c in ref['common_times']}
                for q, c in zip(o['by_date'], r['common_times']): b = B[round(c['year'])]; assert round(c['year']) == q['year']; q.update(rock_above_sea=round(c['rock_above_sea_km3'] - b['rock_above_sea_km3'], 2), books={k: [round(u - v, 2) for u, v in zip(c['movers'][k], b['movers'][k])] for k in c['movers'] if k in b['movers']})
            o['final_books'] = {k: dict(rock=round(v['rock_removed'] - ref['movers'][k]['rock_removed'], 2), net=round(v['raised'] - v['lowered'] - ref['movers'][k]['raised'] + ref['movers'][k]['lowered'], 2), gross=round(v['raised'] + v['lowered'] - ref['movers'][k]['raised'] - ref['movers'][k]['lowered'], 2)) for k, v in r['movers'].items() if k in ref['movers']}
    R['reference_books'] = {k: {a: round(b, 2) for a, b in v.items()} for k, v in ref['movers'].items()}; R['draw_range_books'] = {k: round(max(d['movers'][k]['rock_removed'] for d in D) - min(d['movers'][k]['rock_removed'] for d in D), 2) for k in ref['movers']}
    Path(target).write_text(json.dumps(R, indent=1).replace('NaN', 'null')); return R


def show(R):
    print(R['seed'], 'reference', R['reference'], {k: v['rock_removed'] for k, v in R['reference_books'].items()}, '| range of draws', R['draw_range_books'])
    for n, g in R['groups'].items():
        for run, o in g.items():
            print(' ', n, run, o['steps'], 'steps', o['seconds'], 's err %.0e' % o['worst_mass_error'], o['final'], 'first departure', o['first_departure']); print('     rock', {k: v['rock'] for k, v in o['final_books'].items()}); print('     gross', {k: v['gross'] for k, v in o['final_books'].items()})


if __name__ == '__main__': show(main(*sys.argv[1:]))
