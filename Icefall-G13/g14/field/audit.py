"""Reproducible calibration-domain check. Fixed development examples only."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from observations import compare
from resistance import (G, LOW, MID, HIGH, comiti, ferguson, froude, manning,
                        roughness_layer, solve_parabola)
from transects import ROOT, aggregate, profiles, mid, matched

SEEDS = (281115, 321492)
SCALES = ((20, 0), (40, 0), (60, 0), (80, 0), (40, 20))


def digest(file):
    hasher = hashlib.sha256()
    with open(file, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def percent(ind):
    return 100*np.mean(ind)


def quantiles(x):
    return np.quantile(x, [.1, .5, .9]).tolist()


def sample(d, mask):
    return {k: v[mask] for k, v in d.items()}


def stations(t):
    valid = t['valid']
    dx, Q = t['dx'][valid], t['Q'][valid]
    U = Q/mid(t['A'])[valid]
    W = mid(t['W'])[valid]
    Fr = froude(U, Q/W)
    U0 = Q/mid(t['A0'])[valid]
    Fr0 = froude(U0, Q/mid(t['W0'])[valid])
    slope = -np.diff(t['bed'])[valid]/dx
    slope_eta = -np.diff(t['eta'])[valid]/dx
    above = (t['over'][:-1] | t['over'][1:])[valid]
    result = {}
    for name, keep in {
        'all': np.ones_like(Q, bool),
        'S02_21': (slope >= .02) & (slope <= .21),
        'S08_21': (slope >= .08) & (slope <= .21),
        'S08_21_Q': (slope >= .08) & (slope <= .21) & (Q >= .08) & (Q <= 1.86),
    }.items():
        def share(test):
            return 100*dx[keep & test].sum()/dx[keep].sum()
        result[name] = dict(length_m=dx[keep].sum(), adjusted_Fr_gt1_pct=share(Fr>1),
                            nominal_Fr_gt1_pct=share(Fr0>1), end_overbank_pct=share(above),
                            half_width_Fr_gt1_pct=share(Fr/np.sqrt(2)>1),
                            adverse_bed_pct=share(slope<0), surface_up_gt_one_ppm_pct=share(slope_eta < -1e-6))
    return result


def groups(a, slope='S'):
    S = a[slope]
    broad = (S >= .02) & (S <= .21)
    rc = (S >= .08) & (S <= .21)
    q = rc & (a['lo'] >= .08) & (a['hi'] <= 1.86) & (a['hi'] <= 1.10*a['lo'])
    w = q & (a['W'] >= 1.9) & (a['W'] <= 5.8)
    d = (a['d50'] >= .12) & (a['d50'] <= .29)
    return {'all': np.ones_like(S, bool), 'S02_21': broad, 'S08_21': rc,
            'S08_21_Q': q, 'S08_21_Q_D50': q & d, 'S08_21_Q_W': w,
            'S08_21_Q_W_D50': w & d}


def summarize(a):
    n = len(a['Q'])
    if n == 0:
        return {'N': 0}
    q = a['Q']/a['W']
    fr = froude(a['U'], q)
    fr0 = froude(a['U0'], a['Q']/a['W0'])
    return dict(N=n, native_knots_inside=quantiles(a['n_knots']), Q_m3s=quantiles(a['Q']), W_m=quantiles(a['W']),
                U_mps=quantiles(a['U']), Fr=quantiles(fr), Fr_gt1_pct=percent(fr > 1),
                Fr0_gt1_pct=percent(fr0 > 1), local_gt1_pct=100*np.mean(a['local_super']),
                half_width_gt1_pct=percent(fr > np.sqrt(2)),
                bank_width_gt1_pct=percent(froude(a['U'], a['Q']/a['Wbank']) > 1),
                median_arithmetic_over_transit=np.median(a['average_velocity']/a['U']),
                median_A_transit_over_mean_A=np.median(a['Q']/a['U']/a['mean_area']),
                median_f_proxy=8*np.median(a['S']/fr**2), sigma_m=quantiles(a['sigma']),
                export_D50_m=quantiles(a['d50']))


def scores(predicted, a):
    """Each width is held fixed, irrespective of feasibility. Report deficits."""
    q = a['Q']/a['W']
    r = predicted/a['U']
    area = a['Q']/predicted
    fr = froude(predicted, q)
    return dict(N=int(r.size), U_mps=quantiles(predicted), ratio_to_G13=quantiles(r),
                Fr=quantiles(fr), Fr_gt1_pct=percent(fr > 1),
                area_gt_bank_pct=percent(area > a['capA']),
                required_area_over_bank=quantiles(area/a['capA']))


def envelope(a, d84):
    """Separate geometric sensitivity with fixed average parabolic section."""
    U, W, cap = solve_parabola(a['Q'], a['S'], a['Wbank'], a['H'], a['skew'], d84)
    ok = np.isfinite(U)
    values = dict(N=len(U), feasible=int(ok.sum()), demand_over_capacity=quantiles(a['Q']/cap))
    if ok.any():
        values.update(Fr_gt1_pct=percent(froude(U[ok], a['Q'][ok]/W[ok]) > 1),
                      ratio_to_G13=quantiles(U[ok]/a['U'][ok]))
    return values


def comparisons(a):
    if not len(a['Q']):
        return {'N': 0}
    q, S = a['Q']/a['W'], a['S']
    out = {'n043': scores(manning(q, S), a), 'fixed_bank_n043': envelope(a, None)}
    # Data precision diagnostic only, never impose a minimum roughness on the model.
    usable = a['sigma'] > .001
    out['sigma_at_most_1mm'] = int((~usable).sum())
    for factor, suffix in [(.5, 'half'), (1., 'base'), (2., 'double')]:
        if usable.any():
            u = roughness_layer(q[usable], S[usable], factor*a['sigma'][usable])
            out['bedform_'+suffix] = scores(u, sample(a, usable))
    for key in ['d50', 'supply']:
        if key not in a:
            continue
        for name, ratio in [('low', LOW), ('mid', MID), ('high', HIGH)]:
            d84 = ratio*a[key]
            vpe = ferguson(q, S, d84)
            entry = scores(vpe, a)
            depth_ratio = q/vpe/d84
            entry.update(depth_D84=quantiles(depth_ratio),
                         below_0p1_pct=percent(depth_ratio < .1), above_30_pct=percent(depth_ratio > 30))
            out['vpe_'+key+'_'+name] = entry
            if name == 'mid':
                out['comiti_'+key] = scores(comiti(q, d84), a)
                out['fixed_bank_vpe_'+key] = envelope(a, d84)
                for mult in (.5, 2.):
                    out[f'vpe_{key}_slope_{mult:g}x'] = scores(ferguson(q, mult*S, d84), a)
    if 'supply' in a:
        comparable = (a['supply'] >= .12) & (a['supply'] <= .29)
        out['N_D50_in_analogue'] = int(comparable.sum())
        out['N_D50_W_in_analogue'] = int((comparable & (a['W'] >= 1.9) & (a['W'] <= 5.8)).sum())
        out['formation_D50_m'] = quantiles(a['supply'])
        out['export_over_formation'] = quantiles(a['d50']/a['supply'])
        out['outside_factor_two_pct'] = percent(np.abs(np.log(a['d50']/a['supply'])) > np.log(2))
    return out


def assess(seed, args):
    raw = args.native_root / str(seed) / 'stage6.npz' if args.native_root else None
    t = profiles(args.html, seed, ROOT / 'runs/g14-field', raw)
    result = dict(seed=seed, source_sha256=digest(ROOT / 'runs/g14-field' / f'{seed}.bin'),
                  native_supplied=bool(raw), geometry=t['report'], stations=stations(t),
                  D84_D50_ratios=[LOW, MID, HIGH], percentiles=[10, 50, 90])
    # Fingerprint the native file as a whole.
    if raw:
        result['native_sha256'] = digest(raw)
    for length, offset in SCALES:
        a = aggregate(t, length, offset)
        g = groups(a)
        sub = {name: summarize(sample(a, test)) for name, test in g.items()}
        sub['S08_21_Q_surface'] = summarize(sample(a, groups(a, 'surface')['S08_21_Q']))
        sub['coverage_pct'] = len(a['Q'])*length/t['report']['retained_m']*100
        if length == 80:
            result['matched_80_S08_21_Q'] = matched(t, a, g['S08_21_Q'])
        if length == 40 and offset == 0:
            for group in ['S02_21', 'S08_21_Q', 'S08_21_Q_W_D50']:
                sub[group]['counterfactuals'] = comparisons(sample(a, g[group]))
        result[f'windows_{length}_shift_{offset}'] = sub
    return result


def write(folder, name, data):
    path = folder / name
    path.write_text(json.dumps(data, sort_keys=True, allow_nan=False, indent=1)+'\n', encoding='utf8')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--html', type=Path, default=ROOT.parent/'demo/Icefall-G13.html')
    ap.add_argument('--native-root', type=Path,
                    help='Optional directory containing SEED/stage6.npz, both fixed development seeds')
    ap.add_argument('--out', type=Path, default=ROOT/'runs/g14-field')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out, 'field.json', compare())
    for seed in SEEDS:
        start = time.perf_counter()
        result = assess(seed, args)
        write(args.out, str(seed)+('-native' if args.native_root else '-demo')+'.json', result)
        print(seed, round(time.perf_counter()-start, 2), 'wall seconds', flush=True)
        del result
        gc.collect()


if __name__ == '__main__':
    main()
