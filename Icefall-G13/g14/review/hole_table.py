"""Collects the runs of hole.py into one table. Run:  python hole_table.py OUTPUT.json FOLDER     FOLDER holds f1-NAME/run.json and stock-NAME/run.json
hole_below_0: volume and area between rock floor and present sea level within 1.5 km of (21.5, 17.3) km, steadier than the single lowest node. Keeps the end state, the totals per process, and the footprint every few thousand years. Counts nothing twice and judges nothing.
"""
import json, sys
from pathlib import Path
import numpy as np

ORDER = '750 375 187 held375 held187 caprate375 iceshare375 cap60 cap120 icefull draw1 draw2 draw3'.split()


def main(target, folder):
    rep = {}
    for rock in ('f1', 'stock'):
        for n in ORDER:
            p = Path(folder) / f'{rock}-{n}' / 'run.json'
            if not p.exists(): print('missing', rock, n); continue
            d = json.loads(p.read_text()); e = d['end']; f = e['footprint']; m = f['rock_by_mover']; S = d['steps']; at = lambda y: min(S, key=lambda t: abs(t['year'] - y))['footprint']
            rep[f'{rock}-{n}'] = dict(step=d['step'], options=d['options'], steps=d['steps_taken'], parity=d['parity'], worst_mass_error=d['worst_mass_error'], end=e, ice_peak_Mm3=max(t['footprint']['ice_Mm3'] for t in S), slide_max=max(t['footprint']['limits']['slide_max'] for t in S if t['footprint']['limits']),
                loose_peak=max((t['footprint']['loose_Mm3'], t['year']) for t in S), series=[dict(year=y, **{k: round(at(y)[k], 1) for k in ('lowest_rock', 'loose_Mm3', 'ice_Mm3', 'ice_max', 'thickest_loose')}) for y in range(-58000, -21000, 4000)])
            r = rep[f'{rock}-{n}']; l = f['limits']
            with np.load(p.parent / 'end.npz') as z: near = np.hypot(*(z['xy'] - [21500, 17300]).T) < 1500; low = np.maximum(z['sed'] - z['bed'], 0)[near]; A = z['area'][near]; r['hole_below_0'] = dict(Mm3=round(float((low * A).sum() / 1e6), 1), km2=round(float(A[low > 0].sum() / 1e6), 2))
            print('%-16s n %3d | low %7.1f  ctrl %6.1f  below 0 m %5.0f Mm3 %4.2f km2 | lost %6.0f: ice %5.0f slides %5.0f | law %5.0f cap -%4.0f melt -%4.0f cut %5.0f | ice peak %4.0f Mm3 slide max %3.0f | loose peak %5.1f @%6d | whole: lost %5.0f ice %5.0f slides %5.0f | err %.0e' % (rock + '-' + n, d['steps_taken'], f['lowest_rock'], e['control']['lowest_rock'], *r['hole_below_0'].values(),
                f['rock_lost_Mm3'], -m.get('ice', 0), -m.get('slides', 0), l['rock_law'], l['lost_to_step_cap'], l['lost_to_meltwater'], l['cut'], r['ice_peak_Mm3'], r['slide_max'], *r['loose_peak'], e['whole']['rock_lost_Mm3'], -e['whole']['rock_by_mover']['ice'], -e['whole']['rock_by_mover']['slides'], d['worst_mass_error']))
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
