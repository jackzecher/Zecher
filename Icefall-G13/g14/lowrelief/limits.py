"""Conditional perturbation bounds and near-datum sensitivity. See UNCERTAINTY.md."""
import argparse
from pathlib import Path

import numpy as np

import compare as c
import survey as s


def envelope(z, pitch, b):
    # Only internal central differences (120 or 240 m spans) survive the annulus mask.
    x, y = (np.abs(g) for g in np.gradient(z, pitch))
    t = b/(2*pitch)
    lower = np.rad2deg(np.arctan(np.hypot(np.maximum(x-t,0),np.maximum(y-t,0))))
    upper = np.rad2deg(np.arctan(np.hypot(x+t, y+t)))
    return lower, upper


def reference(z, case):
    z = np.maximum(0., z.astype(float))
    pitch = c.PITCH[case]
    if pitch==120:
        z = z.reshape(192, 2, 192, 2).mean(axis=(1, 3))
    ok = (z>=2) & (z<=200) & s.inset(z.shape,1440//pitch)
    key = s.parent(z,pitch)[2]
    bounds = {}
    for b in (0, 1, 2, 4, 8):
        lo, hi = envelope(z,pitch,b)
        tests = [(lo>=4)&(hi<12), (hi>=4)&(lo<12), hi<8, lo<8]
        bounds[b] = {}
        for k in np.unique(key[ok]):
            mask = ok & (key==k)
            bounds[b][f'{k:03}'] = np.array([u[mask].mean() for u in tests])
    return bounds


def bands(data, above):
    return dict(native={k:r for k,r in data['native'].items() if (int(k[0])>0)==above})


def probe(seed, ref, fields, case, bounds):
    strata = {name:c.sectors(v,case,'parent') for name,v in fields.items()}
    _, ids, weights = c.overlap(strata,1)
    rows=list(c.match(seed,fields,ref,case,'parent',1))
    lo = dict(seed=seed, reference=ref, case=case, overlap=weights.sum())
    if not ids:
        yield lo
        return
    weights /= weights.sum()
    for b, values in bounds.items():
        r0,r1,g0,g1 = weights @ np.array([values[k] for k in ids])
        if not b:
            reference_row,=[r for r in rows if r['field']==ref]
            s.verify(np.allclose((r0,r1,g0,g1), [reference_row['ramps']]*2 + [reference_row['gentle']]*2,
                                 rtol=0,atol=1e-12), 'zero perturbation differs')
        row = dict(**lo, pair_range_m=b, ramps_min=r0, ramps_max=r1, gentle_min=g0, gentle_max=g1)
        for r in rows:
            if r['field']!=ref:
                row[r['field']+'_ramps']=r['ramps']
                row[r['field']+'_gentle']=r['gentle']
        yield row


def main(base, out, trial=None):
    out.mkdir(exist_ok=True,parents=True)
    controls = {r:c.read(base/f'{r}.json',r) for r in c.REFS}
    data_path = c.HERE.parents[1]/'validation/reference/benchmark/controls.npz'
    with np.load(data_path, allow_pickle=False) as d:
        s.verify(all(t['meta']['controls_sha256']==s.digest(data_path) for t in controls.values()),
                 'reference identity')
        bounds = {(r,j):reference(d[r],j) for r in c.REFS for j in ('native','coarse')}
    for folder,roles in zip((base,trial),c.GROUPS):
        if not folder:
            continue
        limits, split, planes = [], [], []
        for seed in s.SEEDS:
            runs=list(roles)
            if folder==trial and (folder/f'rounding-{seed}.json').exists():
                runs.append('rounding')
            pair={name:c.read(folder/f'{name}-{seed}.json',name,seed) for name in runs}
            for ref in c.REFS:
                fields={ref:controls[ref], **pair}
                for case in ('native','coarse'):
                    limits.extend(probe(seed, ref, fields, case, bounds[(ref,case)]))
                for above in (True,False):
                    samples={name:bands(d,above) for name,d in fields.items()}
                    for row in c.match(seed,samples,ref,'native','parent',1):
                        split.append(dict(band='20-200' if above else '2-<20',**row))
                control, *models=list(c.match(seed,fields,ref,'native','plane',1))
                for model in models:
                    info=dict(seed=seed,reference=ref,field=model['field'],overlap=model['overlap'])
                    if 'mean_rms_m' in model:
                        delta=model['mean_rms_m']-control['mean_rms_m']
                        info.update(model_minus_reference_m=delta,necessary_range_m=2*abs(delta))
                    planes.append(info)
        for name, rows in (('limits',limits),('height',split),('range',planes)):
            c.write(out/(roles[1]+'-'+name+'.csv'),rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('summaries',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--trial',type=Path)
    args=cli.parse_args()
    main(args.summaries,args.out,args.trial)
