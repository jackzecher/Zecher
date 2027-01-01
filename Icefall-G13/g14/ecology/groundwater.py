"""Water-table and storm competition E2. Run after E1 for paired comparisons."""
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
from numba import njit

from aquifer import equilibrium, network
from experiment import agreement, summarize
from observer import Survey, baseline, block, snapshot
from storms import Scenario, Weather, succession


@njit
def contacts(p, nb, weight, depth, majority):
    """Weight each source by its footprint. Give eligible neighbors equal mass."""
    n = len(weight)
    # Columns: area, water-table jump, grass pair, mean absolute depth change.
    out = np.zeros((2, 4))
    for i in range(n):
        if weight[i] <= 0:
            continue
        count = 0
        for e in range(p[i], p[i+1]):
            if weight[nb[e]] > 0:
                count += 1
        if count == 0:
            continue
        for e in range(p[i], p[i+1]):
            j = nb[e]
            if weight[j] > 0:
                w = weight[i] / count
                diff = abs(depth[i] - depth[j])
                for row in range(1 + int(majority[i])):
                    out[row, 0] += w
                    out[row, 1] += w * (diff > .28)
                    out[row, 2] += w * majority[j]
                    out[row, 3] += w * diff
    return out


def adjacency(m, weight, depth, eco):
    stats = contacts(m.p, m.nb, weight, depth, eco['grass'] >= .5)
    return {key: dict(area_km2=float(row[0]),
                      neighbor_jump_over28cm=float(row[1]/row[0]) if row[0] else None,
                      majority_neighbor=float(row[2]/row[0]) if row[0] else None,
                      mean_depth_change_m=float(row[3]/row[0]) if row[0] else None)
            for key, row in zip(('all', 'majority_grass'), stats)}


def evaluate(seed, release, out, maps):
    print('Hydraulic check', seed, flush=True)
    start = time.monotonic()
    obj = snapshot(release, seed)
    kw, base = baseline(obj)
    s = Survey(obj)
    b = s.reproduce(seed, base)
    net, replication = network(obj, release, seed)
    print('Legacy depth reproduced, largest absolute error', replication, 'm', flush=True)
    weight = s.weights

    def depth_report(depth):
        return dict(depth_m_p05_p50_p95=summarize(depth, weight),
                    depth_under14cm=float(weight[depth < .14].sum()/weight.sum()),
                    depth_14to42cm=float(weight[(depth >= .14) & (depth < .42)].sum()/weight.sum()),
                    saturation=float(weight[depth == 0.].sum()/weight.sum()))

    trial = dict(seed=seed, max_legacy_replay_error_m=replication,
                 g13=dict(grass=b, hydrology=depth_report(kw['depth']),
                          neighbors=adjacency(obj.mesh, weight, kw['depth'], base)),
                 changes={})
    stored = {}
    for label, factor in [('central', 1.), ('half', .5), ('double', 2.)]:
        t0 = time.monotonic()
        depth, seepage, ledger = equilibrium(net, factor)
        print(label, 'hydraulic solve', round(time.monotonic()-t0, 2), 's', ledger, flush=True)
        site = dict(kw, depth=depth)
        hydro_only = succession(site, 0., 0.)
        hydro = s.stats(hydro_only)
        print(label, 'E2 hydro only', hydro['equivalent60_km2'], hydro['grass60']['km2'],
              hydro['grass60']['largest_km2'], flush=True)
        trial['changes'][label] = dict(
            trans_multiplier=factor, water_budget=ledger, hydrology=depth_report(depth),
            no_wind=hydro, neighbors=adjacency(obj.mesh, weight, depth, hydro_only))
        stored[label] = depth
        if label == 'central' and maps:
            dry_grid = net.drain == 0
            seepage[~dry_grid] = 0
            np.savez_compressed(out / f'{seed}-water.npz', depth=s.field(depth),
                                hydro_only=s.field(hydro_only['grass']),
                                seepage=s.field(seepage / obj.mesh.area))
        del site, hydro_only, seepage
    del net
    weather = Weather(obj)
    _, (tree, shrub) = next(weather.hazards({'central': Scenario()}))
    reference = json.loads((out / f'{seed}-E1.json').read_text())['experiments']['central']
    old = succession(kw, tree, shrub)
    if s.stats(old)['grass60'] != reference['grass60']:
        raise ValueError('Central wind control differs from E1')
    old_grass = block(s.field(old['grass']))
    del old
    for label, depth in stored.items():
        joint = succession(dict(kw, depth=depth), tree, shrub)
        current = s.stats(joint)
        current['vs_wind_only'] = agreement(old_grass, block(s.field(joint['grass'])), s)
        trial['changes'][label]['with_wind'] = current
        print(label, 'E2 plus wind', current['equivalent60_km2'], current['grass60']['km2'],
              current['grass60']['largest_km2'], flush=True)
        if label == 'central' and maps:
            np.savez_compressed(out / f'{seed}-joint.npz',
                                **{k: s.field(joint[k]) for k in ('forest', 'shrub', 'grass', 'wet', 'bare')})
        del joint
    (out / f'{seed}-E2.json').write_text(json.dumps(trial, allow_nan=False, indent=2)+'\n')
    print('Elapsed', round(time.monotonic()-start, 2), 's, peak RSS',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, 'KiB', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release', type=Path, default=Path('release'))
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    p.add_argument('--maps', action='store_true')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for development_seed in (281115, 321492):
        evaluate(development_seed, args.release, args.out, args.maps)
