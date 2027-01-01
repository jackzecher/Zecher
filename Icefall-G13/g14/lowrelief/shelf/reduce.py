"""Aggregate native inventories and histories by L1 geography on two existing development pairs."""
from argparse import ArgumentParser
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import resource
import sys
import numpy as np

import extract
import history
from tins import HERE, check

sys.path.insert(0, str(HERE.parent))
import survey as l1

LABELS = ('gentle', 'other')
HIGH = HERE.parent/'relief_class/evidence'
ORIGINAL = HERE.parent/'evidence/local.json.gz'
PIXEL = 3600.


def reports(path):
    strings = json.loads(gzip.decompress(path.read_bytes()))
    return {Path(key).stem: json.loads(text) for key, text in strings.items()}


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def split(z):
    check(z.shape == (384, 384) and np.isfinite(z).all(), 'invalid 60 m grid')
    land = np.maximum(0., z)
    grade = l1.angles(land, 60)
    context = l1.parent(land, 60)[2]
    count = (z >= 2.) & (z <= 200.) & l1.inset(z.shape, 24)
    masks = {}
    for i in range(4):
        take = count & (context//100 == i)
        masks[i, 'gentle'] = take & (grade < 8.)
        masks[i, 'other'] = take & (grade >= 8.)
    check(np.array_equal(sum(masks.values()), count), 'exclusive and complete lowlands')
    return context, masks


def frame(path, seed, arm, original):
    name = f'{arm}-{seed}'
    with np.load(path/name/'support.npz', allow_pickle=False) as pack:
        z = pack['z']
    final = json.loads((extract.BASE/(name+'.json')).read_bytes())['final']
    record = original[name]
    check(sha256(z.astype('<f8').tobytes()).hexdigest() ==
          record['surface_sha256'] == final['elevation_sha256'], 'wrong L1 surface')
    check(l1.strata(np.maximum(0., z), 'native') == record['native'], 'L1 mismatch')
    return z, *split(z)


def material(grids, diagnostics=None):
    d = {}
    for name, tag in (('sed','S'), ('bed','B'), ('cum','U')):
        a, b, c = (grids[k+'_'+name] for k in 'abc')
        d['initial_'+tag] = a
        d['remap_'+tag] = b-a
        d['d'+tag] = c-b
        d['final_'+tag] = c
        err = np.max(abs(c - (a + (b-a) + (c-b))))
        check(err < 1e-8, 'local decomposition')
    d['net_surface'] = d['dB'] - d['dU']
    d['net_rock'] = d['net_surface'] - d['dS']
    d['net_bundle'] = grids['c_marine'] - grids['b_marine']
    for name in ('wear','overbank'):
        v = d[name] = grids['c_'+name] - grids['b_'+name]
        ok = bool(v.min() > -1e-7)
        if diagnostics is None or name == 'overbank':
            check(ok, 'negative '+name)
        if diagnostics is not None:
            bad = v <= -1e-7
            diagnostics[name] = dict(min_m=float(v.min()), nondecreasing=ok,
                violations=int(bad.sum()), negative_m3=float(np.minimum(0.,v).sum()*PIXEL),
                worst_cell=list(map(int,np.unravel_index(v.argmin(),v.shape))))
            if not ok:
                # Keep the failed check. Remove wear from inferred results for this archive.
                print(f'{name} monotonicity failed, withholding {name}',flush=True)
                del d[name]
    return d


def inventory(mask, native, d):
    a = {k: v[mask] for k, v in d.items()}
    row = {k: x.mean() for k, x in a.items()}
    for k in ('initial_S', 'final_S', 'dS', 'net_surface', 'net_rock'):
        row[k+'_med'] = np.median(a[k])
    for k in ('initial_S', 'final_S', 'dS'):
        row[k+'_m3'] = a[k].sum()*PIXEL
    for k in ('dS', 'net_surface', 'net_rock', 'remap_S', 'remap_B'):
        x = a[k]
        pos, neg = np.maximum(x, 0.), np.minimum(x, 0.)
        row[k+'_plus_m3'] = pos.sum()*PIXEL
        row[k+'_minus_m3'] = neg.sum()*PIXEL
        row[k+'_gain'] = (x > 1e-6).mean()
    for k in ('ocean', 'pond', 'ice'):
        for step in ('a', 'c'):
            row[step+'_'+k] = native[step+'_'+k][mask].mean()
    # Arithmetic diagnostics only. Neither is the counterfactual result of disabling a process.
    row['start_below_zero'] = (a['initial_B'] < 0.).mean()
    row['below_zero_less_net_stock'] = ((a['final_B'] > 0.) & (a['final_B'] - a['dS'] < 0.)).mean()
    row['below_zero_less_stock'] = ((a['final_B'] > 0.) & (a['final_B'] - a['final_S'] < 0.)).mean()
    return row


def snapshots(mask, archive, native):
    row = {k: arr[mask].mean() for k, arr in archive.items()}
    for key, x in (('late_final',native['c_bed']), ('late_hdiff',native['c_bed']-native['a_bed']),
                   ('late_at_start',native['a_ocean']), ('late_ice_start',native['a_ice']),
                   ('late_pond_start',native['a_pond']), ('current_ocean',native['c_ocean']),
                   ('current_pond',native['c_pond']), ('current_ice',native['c_ice'])):
        row[key+'_mae'] = abs(archive[key][mask]-x[mask]).mean()
    return row


def distribution(doc):
    counts = np.zeros(400)
    for k, record in doc['native'].items():
        counts[int(k)] = sum(record['n'])
    return counts


def weighted(seed, arm, original, context, masks, archive, d):
    """Per-cell weights from minimum mass by L1f context. Restrict after matching."""
    profiles = {name: distribution(original[f'{name}-{seed}']) for name in extract.ARMS}
    source = profiles[arm]
    labels = sum(masks.values()).astype(bool)
    rates = {k: v for k,v in d.items() if k in ('initial_S','final_S','dS','net_surface','dU','wear')}
    for k in ('cycle_any','cycle_omit_high','cycle_adjacent','cycle_all_dry','late_any','late_zero_start',
              'late_fixed_zero','late_all_dry','stable_any'):
        rates[k] = archive[k]
    profiles_all = reports(HIGH/'high_reports.json.gz')
    control = {r['reference']: r for r in rows(HIGH/'local-slopes.csv') if r['seed'] == str(seed)
               and r['field'] == arm and r['mode'] == 'parent' and r['minimum'] == '1'}
    by_level = {(r['reference'], int(r['level'])):r for r in rows(HIGH/'elevation.csv')
                if r['seed'] == str(seed) and r['group'] == 'local' and r['minimum'] == '1'}
    check(profiles_all.keys() == control.keys(), 'L1f control list')
    for name, obs in profiles_all.items():
        vectors = [*profiles.values(), distribution(obs)]
        minima = np.minimum.reduce([v/v.sum() for v in vectors])
        common = minima.sum()
        check(abs(common - float(control[name]['overlap'])) < 1e-7, 'L1f overlap')
        lookup = np.divide(minima, source, out=np.zeros_like(source), where=source > 0)
        weights = lookup[context] * labels
        check(abs(weights.sum() - common) < 1e-12, 'model weight')
        check((weights>0).sum() == int(control[name]['cells']), 'L1f support')
        gentle_total = 0.
        for i in range(4):
            mask = masks[i,'gentle'] & (weights > 0)
            mass = weights[mask].sum()
            gentle_total += mass
            level = mass + weights[masks[i,'other']].sum()
            sample = int(mask.sum())
            rec = dict(reference=name, level=i, overlap=common, level_share=level/common,
                       cells=sample, gentle=mass/level if level else None,
                       **{k: None for k in rates})
            if arm == 'F1' and level:
                cmp = by_level[name, i]
                check(abs(rec['gentle'] - float(cmp['model_gentle'])) < 1e-7 and
                      abs(rec['level_share'] - float(cmp['weight'])) < 1e-7, 'L1f band')
            if sample:
                w = weights[mask]/mass
                rec.update({k: w@v[mask] for k, v in rates.items()})
            yield rec
        check(abs(gentle_total/common - float(control[name]['gentle'])) < 1e-7, 'L1f pooled')


def analyze(path, root, support, seed, arm, out):
    originals = reports(ORIGINAL)
    names = {role: frame(support, seed, role, originals) for role in extract.ARMS}
    z, context, masks = names[arm]
    history_file = extract.inputs(seed, arm, root)[0][2]
    focus = {'near': masks[0,'gentle'], 'upper': masks[3,'gentle']}
    history_grids, timeline = history.main(history_file, focus)
    name = f'{arm}-{seed}'
    with np.load(path/(name+'.npz'), allow_pickle=False) as archive:
        data = dict(archive)
    proof = json.loads((path/(name+'.json')).read_bytes())
    proof['monotonicity'] = {}
    full = material(data, proof['monotonicity'])
    _, exact = split(data['c_bed'])
    pair = names[next(role for role in extract.ARMS if role != arm)][2]
    table = {'timeline': timeline, 'inventory': [], 'snapshots': [], 'footprints': []}
    for key, mask in masks.items():
        n = int(mask.sum())
        check(n > 0, 'empty original mask')
        tag = dict(level=key[0], grade=key[1], cells=n, km2=n*PIXEL/1e6)
        table['inventory'].append(dict(**tag, **inventory(mask, data, full)))
        table['snapshots'].append(dict(**tag, **snapshots(mask, history_grids, data)))
        for code, selection in (('observer',mask), ('integrated',exact[key]), ('other_arm',pair[key])):
            nn = int(selection.sum())
            check(nn > 0, 'empty comparison footprint')
            vals = {k:v[selection].mean() for k, v in full.items()
                    if k in ('final_B','initial_S','remap_S','dS','final_S','net_surface','dU','wear')}
            for k in ('cycle_any','late_any','late_adjacent','stable_any','late_zero_start'):
                vals[k] = history_grids[k][selection].mean()
            tag_alt = dict(level=key[0], grade=key[1], footprint=code, cells=nn,
                           common=int((selection & mask).sum()), km2=nn*PIXEL/1e6,
                           mean_L1=z[selection].mean(), observer_mae=abs(z-data['c_bed'])[selection].mean())
            table['footprints'].append(dict(**tag_alt, **vals))
    table['matched'] = list(weighted(seed,arm,originals,context,masks,history_grids,full))
    out.mkdir(parents=True,exist_ok=True)
    with (out/(name+'.json')).open('x') as f:
        json.dump(dict(seed=seed, arm=arm, tables=table, proof=proof),
                  f, allow_nan=False)
    print(name, 'done', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('path','root','support'):
        cli.add_argument(name,type=Path)
    cli.add_argument('seed',type=int,choices=extract.SEEDS)
    cli.add_argument('arm',choices=extract.ARMS)
    cli.add_argument('out',type=Path)
    analyze(**vars(cli.parse_args()))
