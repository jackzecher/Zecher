"""V1. Replay S1 from its post-spinup checkpoint and collect daily exposures.

From Icefall-G13 run with -B and a private NUMBA_CACHE_DIR. No S1 files are
written. Pairs in the additional soil-column experiment have their own mass
check and never enter the shared aquifer or stream network.
"""
from pathlib import Path
import argparse
import json
import math
import resource
import sys
import time

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
SEASONS = HERE.parent / 'seasons'
sys.path.insert(0, str(SEASONS))
import model
import daily
import weather
from run import restore


# Y(z) = 1 - beta**(100*z) with z in m. Woody pioneer is an interpolation.
BETA = (.977, .965, .943)
DECAY = tuple(100 * math.log(v) for v in BETA)
NAMES = ('active', 'heat', 'snow', 'water_depth', 'soil_deficit', 'dry',
         'tree', 'shrub', 'herb', 'saturated', 'warm', 'warm_sum',
         'flat_active', 'flat_heat', 'flat_deficit', 'flat_dry', 'rain',
         'tree_deep', 'shrub_deep', 'herb_deep')


@njit
def roots(z, depth, decay):
    """Fraction of the rooting profile below the water table.

    A site without substrate has no support in the vegetation model.
    """
    if z <= 0. or depth >= z:
        return 0.
    return max(0., 1. - math.expm1(decay*depth)/math.expm1(decay*z))


@njit
def observe(ids, total, temp, amplitude, amount, rate, uniform, pet_weight,
            elev, fc, pet, alpha, plant, water, ci, snow, alt_snow, alt_plant):
    # Column perturbation uses the same daily total over all root-bearing cells.
    # No lateral exchange or groundwater withdrawal in the S1 soil bucket.
    worst = 0.
    for k, i in enumerate(ids):
        t = temp - .0062*elev[i]
        a = alt_snow[k]
        b = alt_plant[k]
        # Each eligible soil column is ice-free.
        s, _, r, et, f, h, _, _, _ = daily.column(
            uniform, t, amplitude, 1., a, 0., b, fc[i], pet_weight*pet[i], alpha[i])
        alt_snow[k] = s
        alt_plant[k] = r
        worst = max(worst, abs(uniform - et - f - h - (s-a) - (r-b)))
        if not (s >= 0 and 0 <= r <= fc[i] and 0 <= plant[i] <= fc[i]
                and snow[i] >= 0 and water[i] <= 0 and ci[i] > 0):
            raise ArithmeticError('invalid land water or ice')
        p = total[k]
        depth = -water[i]*ci[i]
        p[2] += snow[i] >= .01
        p[3] += depth
        p[16] += amount * rate[i]
        if t <= .9:
            continue
        p[10] += 1
        p[11] += t
        if s < .01:
            p[12] += 1
            p[13] += t
            p[14] += max(0., 1.-r/(.70*fc[i]))
            p[15] += r < .35*fc[i]
        if snow[i] >= .01:
            continue
        p[0] += 1
        p[1] += t
        p[4] += max(0., 1.-plant[i]/(.70*fc[i]))
        p[5] += plant[i] < .35*fc[i]
        # Use the same 1 m limit as S1, excluding its 15 mm residual store
        # on rock. The sensitivity assumes the roots can explore fractures.
        z = min(1., max(0., (fc[i]-.015)/.15))
        for j in range(3):
            p[6+j] += roots(z, depth, DECAY[j])
            p[17+j] += math.exp(DECAY[j]*depth)
        p[9] += depth < .1
    return worst


def read_config(root, seed):
    path = root / str(seed)
    cfg = json.loads((path / 'plan.json').read_text())
    for key, expected in dict(steps=1, dry=False, instant=False, reverse=False,
                              mobility=1., years=5, weather=20270101, seed=seed,
                              annual_day_count=365).items():
        if cfg[key] != expected:
            raise ValueError((key, cfg[key]))
    for name in ('model.py', 'run.py', 'weather.py', 'daily.py'):
        if model.sha(SEASONS/name) != cfg['code'][name]:
            raise ValueError('S1 source changed: '+name)
    return cfg


def checkpoint(out, name, **kwargs):
    tmp = out / (name+'.part.npz')
    np.savez_compressed(tmp, **kwargs)
    tmp.replace(out / (name+'.npz'))


def run(release, supply, source, seed, out):
    t0 = time.monotonic()
    dest = out / str(seed)
    dest.mkdir(exist_ok=True, parents=True)
    src = source / str(seed)
    cfg = read_config(source, seed)
    m = model.terrain(release/str(seed)/'stage6.npz', supply/f'{seed}-new.npz', seed)
    if cfg['input_sha256'] != m.info['input_sha256']:
        raise ValueError('S1 and terrain disagree')
    met = weather.weather(cfg['years'], cfg['weather'])
    with np.load(src/'sites.npz') as archive:
        np.testing.assert_array_equal(archive['met'], met)
        np.testing.assert_array_equal(archive['ids'], m.obs)
    x = model.start(m)
    scratch = model.scratch(m)
    restore(src/'state-1.npz', x)
    ids = np.flatnonzero(m.fc > 0)
    if np.any(m.mode[ids] != 0) or np.any(x.ice[ids] != 0) or not ids.size:
        raise ValueError('S1 terrestrial support changed')
    weights = m.area[ids]
    local = (m.rain[:, ids] @ weights) / weights.sum()
    np.testing.assert_allclose(((m.rain[:, ids] - local[:, None]) @ weights) / weights.sum(),
                               0., atol=1.e-12, rtol=0.)
    other_snow, other_plant = x.snow[ids], x.plant[ids]
    report = dict(seed=seed, input_sha256=cfg['input_sha256'],
                  plan_sha256=model.sha(src/'plan.json'), days=1095, soil_nodes=len(ids),
                  soil_area_m2=weights.sum(), gauges=len(m.obs), forcing_sha256=model.sha(Path(__file__)),
                  years=[], initial_sha256=model.sha(src/'state-1.npz'))
    print(seed, 'prepared', len(ids), 'soil sites', round(time.monotonic()-t0, 1), flush=True)
    for yr in (2, 3, 4):
        start = time.monotonic()
        tot = np.zeros((len(ids), len(NAMES)))
        with np.load(src/f'year-{yr}.npz') as year:
            ref = year['budgets']
            quarter = year['quarters']
        traces = np.load(src/f'q-{yr}.npy', mmap_mode='r')
        err = 0.
        column_error = 0.
        for day in range(365):
            d = yr*365 + day
            month, direction, amount, temp = met[d]
            angle = int(direction)
            amp = .5*(weather.HI[int(month)-1] - weather.LO[int(month)-1])
            q, ledger = model.advance(m, x, scratch, met[d], d)
            if np.any(q < 0) or not np.isfinite(q).all():
                raise ArithmeticError('invalid discharge')
            err = max(err, abs(model.verify(ledger)).max())
            np.testing.assert_array_equal(ledger, ref[day])
            np.testing.assert_array_equal(q[m.obs].astype('<f4'), traces[day])
            e = observe(ids, tot, temp, amp, amount, m.rain[angle], amount*local[angle],
                        model.WEIGHT[d % 365], m.elev, m.fc, m.pet, m.alpha, x.plant,
                        x.water, m.ci, x.snow, other_snow, other_plant)
            column_error = max(column_error, e)
            marks = (90, 182, 274, 364)
            if day in marks:
                for k, a in enumerate((x.snow, x.ice, -x.water*m.ci, x.plant)):
                    np.testing.assert_array_equal(a.astype('<f4'), quarter[marks.index(day), k])
            if day == 0 or (day+1) % 60 == 0:
                print(seed, yr, day+1, round(time.monotonic()-start, 2),
                      'RSS KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
        del quarter, traces
        state = src/f'state-{yr}.npz'
        with np.load(state) as terminal:
            for name, a in vars(x).items():
                np.testing.assert_array_equal(a, terminal[name])
                if not np.isfinite(a).all() or (name != 'water' and np.any(a < 0)) or (
                        name == 'water' and np.any(a > 0)):
                    raise ArithmeticError(name)
        if not np.isfinite(tot).all() or tot.min() < 0. or column_error > 1.e-12:
            raise ArithmeticError('daily exposure or alternative mass balance')
        # Exposures are independent of any measurement or vegetation model.
        checkpoint(dest, f'exposure-{yr}', input_sha256=cfg['input_sha256'],
                   ids=ids.astype('<i4'), names=np.asarray(NAMES), totals=tot.astype('<f4'))
        rec = dict(year=yr+1, max_budget_error_m3=err, max_column_error_m=column_error,
                   state_sha256=model.sha(state), weather_response_sha256=model.sha(src/f'year-{yr}.npz'),
                   elapsed_s=round(time.monotonic()-start, 3),
                   peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        report['years'].append(rec)
        report['elapsed_s'] = round(time.monotonic()-t0, 3)
        (dest/'replay.json').write_text(json.dumps(report, indent=1, allow_nan=False)+'\n')
        print(seed, rec, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('release', 'supply', 'source', 'out'):
        parser.add_argument(name, type=Path)
    parser.add_argument('seed', type=int, choices=(281115, 321492))
    run(**vars(parser.parse_args()))
