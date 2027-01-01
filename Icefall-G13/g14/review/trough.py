"""How deep did the ice dig at one place, and when? Read only, from the saved stages. Written after the F1 lake on 281115 was found, so it explains a result and tests nothing.
Within 1.5 km of (21.5, 17.3) km: lowest ground, lowest rock floor (ground minus loose material), thickest loose material and the largest value of the icemax field, at the end of each stage.
lowest_point: at the node with the lowest rock at the end of stage 5, how much ice, slides and rivers removed or moved during stage 5 (running totals, stages 4 and 5 share one mesh).
Run:  python trough.py OUTPUT.json LABEL=FOLDER [LABEL=FOLDER ...]        folders hold stage1.npz to stage6.npz
"""
import json, sys
from pathlib import Path
import numpy as np


def main(target, *jobs):
    rep = {}
    for job in jobs:
        name, d = job.split('=', 1); rep[name] = []
        for s in range(1, 7):
            with np.load(Path(d) / f'stage{s}.npz') as f:
                m = np.hypot(f['xy'][:, 0] - 21500, f['xy'][:, 1] - 17300) < 1500; bed, sed = f['f_bed'][m], f['f_sed'][m]
                rep[name].append(dict(stage=s, year=float(f['t']), lowest_ground_m=round(float(bed.min()), 1), lowest_rock_m=round(float((bed - sed).min()), 1), thickest_loose_m=round(float(sed.max()), 1), loose_million_m3=round(float((sed * f['area'][m]).sum() / 1e6), 1), icemax_field_m=round(float(f['f_icemax'][m].max()), 1)))
        a, b = (np.load(Path(d) / f'stage{s}.npz') for s in (4, 5)); assert np.array_equal(a['xy'], b['xy'])
        near = np.where(np.hypot(b['xy'][:, 0] - 21500, b['xy'][:, 1] - 17300) < 1500)[0]; i = near[np.argmin((b['f_bed'] - b['f_sed'])[near])]
        rep[name].append(dict(lowest_point=dict(xy_m=[round(float(v)) for v in b['xy'][i]], rock_before_m=round(float(a['f_bed'][i] - a['f_sed'][i]), 1), rock_after_m=round(float(b['f_bed'][i] - b['f_sed'][i]), 1), **{k + '_m': round(float(b['f_' + f][i] - a['f_' + f][i]), 1) for k, f in (('ice', 'glac'), ('slides', 'slid'), ('rivers', 'river'))})))
        print(name, rep[name][-1]['lowest_point'], [(r['year'], r['lowest_rock_m'], r['thickest_loose_m'], r['icemax_field_m']) for r in rep[name][3:6]])
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
