"""Wind and terrestrial succession E1. Run from Icefall-G13, see README.md."""
import os
from pathlib import Path
import argparse
import json
import resource
import time

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS',
            'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np

from observer import COVERS, Survey, baseline, patch, snapshot
from storms import DAYS, Scenario, Weather, fit, succession


GROUPS = [
    dict(central=Scenario(), no_shrub_damage=Scenario(shrub_height=0),
         onset_minus10=Scenario(onset=42.*.90), onset_plus10=Scenario(onset=42.*1.1),
         quarter_damage=Scenario(efficiency=.25), strong_cape=Scenario(station='South West Cape'),
         short_fetch=Scenario(adjust=750.), long_fetch=Scenario(adjust=3000.)),
    dict(reversed=Scenario(rotation=180.)),
    dict(no_spread=Scenario(spread=0.)),
    dict(coarse=Scenario(exposure_dx=120)),
    dict(angular_7=Scenario(n_sector=7)),
]


def summarize(x, weights):
    take = weights > 0.
    if not take.any():
        return None
    value = x[take]
    w = weights[take]
    order = value.argsort()
    rank = np.searchsorted(w[order].cumsum(), w.sum() * np.array([.05, .5, .95]))
    return [float(v) for v in value[order[rank]]]


def marginal(inputs, base, out, tree, shrub, survey):
    """Disaggregate response at native sites by exposure, climate and substrate."""
    weight = survey.weights
    report = {}
    age = np.minimum(inputs['scarage'], inputs['floodage'])
    for name, which in [
        ('sheltered_tree_loss_lt0.001', tree < .001),
        ('intermediate_tree_loss', (tree >= .001) & (tree < .05)),
        ('exposed_tree_loss_ge0.05', tree >= .05),
        ('shallow_water_lt14cm', inputs['depth'] < .14),
        ('intermediate_water_14to42cm', (inputs['depth'] >= .14) & (inputs['depth'] < .42)),
        ('deep_water_ge42cm', inputs['depth'] >= .42),
        ('thin_sediment_lt38cm', inputs['sediment'] < .38),
        ('scar_or_burial_age_lt400yr', age < 400),
    ]:
        w = weight * which
        if w.sum() > 0:
            report[name] = dict(km2=float(w.sum()),
                                g13={k: float(w @ base[k] / w.sum()) for k in COVERS},
                                changed={k: float(w @ out[k] / w.sum()) for k in COVERS})
    return dict(tree_annual_hazard_p05_p50_p95=summarize(tree, weight),
                shrub_annual_hazard_p05_p50_p95=summarize(shrub, weight), strata=report)


def agreement(central, other, survey):
    """Grassland change at fixed sites. Empty union is undefined."""
    a, b = central, other
    take = survey.low60
    c, d = a[take] >= .5, b[take] >= .5
    union = (c | d).sum()
    return dict(grass60_rms_delta=float(np.sqrt(np.mean((a[take] - b[take])**2))),
                grass60_changed_km2=float((c ^ d).sum() * .0036),
                majority_jaccard=float((c & d).sum() / union) if union else None)


def run(seed, release, folder, maps):
    from observer import block
    print('Evaluating', seed, flush=True)
    t0 = time.monotonic()
    island = snapshot(release, seed)
    inputs, base = baseline(island)
    measure = Survey(island)
    control = measure.reproduce(seed, base)
    zero = succession(inputs, 0., 0.)
    for key in base:
        np.testing.assert_array_equal(zero[key], base[key])
    del zero
    data = dict(seed=seed, verified_g13_observer=True, identical_when_disabled=True,
                climate={name: dict(zip(['shape', 'scale_m_s'], fit(*days)))
                         for name, days in DAYS.items()},
                gentle20=patch(measure.low20, 20), gentle60=patch(measure.low60, 60),
                experiments={'g13': control})
    print('Baseline verified. G13', control['equivalent60_km2'], flush=True)
    weather = Weather(island)
    center = None
    for group in GROUPS:
        step = time.monotonic()
        for name, (tree, shrub) in weather.hazards(group):
            eco = succession(inputs, tree, shrub)
            # At fixed input conditions, extra woody turnover cannot raise
            # forest or remove roots, established grass opportunity or marsh.
            if (np.max(eco['forest'] - base['forest']) > 1.e-12 or
                    np.max(base['grass'] - eco['grass']) > 1.e-12 or
                    np.max(base['wet'] - eco['wet']) > 1.e-12):
                raise ValueError('Unexpected competition response')
            g = block(measure.field(eco['grass']))
            if name == 'central':
                center = g
                data['native'] = marginal(inputs, base, eco, tree, shrub, measure)
                data['experiments']['g13']['vs_central'] = agreement(
                    g, block(measure.field(base['grass'])), measure)
                if maps:
                    np.savez_compressed(folder / f'{seed}-cover.npz',
                        z=measure.z, sea=measure.sea, standing=measure.standing,
                        eligible=measure.low20, eligible60=measure.low60,
                        water_table=measure.field(inputs['depth']),
                        g13=measure.field(base['grass']),
                        tree=measure.field(tree), scrub_loss=measure.field(shrub),
                        **{key: measure.field(eco[key]) for key in COVERS})
            result = measure.stats(eco)
            result['parameters'] = vars(group[name])
            result['vs_central'] = agreement(center, g, measure)
            data['experiments'][name] = result
            print(f"{name:<16} equivalent {result['equivalent60_km2']:8.4f}  majority "
                  f"{result['grass60']['km2']:8.4f}  largest {result['grass60']['largest_km2']:8.4f}",
                  flush=True)
            del tree, shrub, eco
        print('Elapsed group', round(time.monotonic()-step, 1), 's', flush=True)
    (folder / f'{seed}-E1.json').write_text(json.dumps(data, allow_nan=False, indent=2)+'\n')
    print('Elapsed', round(time.monotonic()-t0, 2), 's, peak RSS',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, default=Path('release'))
    parser.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    parser.add_argument('--maps', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for development_seed in (281115, 321492):
        run(development_seed, args.release, args.out, args.maps)
