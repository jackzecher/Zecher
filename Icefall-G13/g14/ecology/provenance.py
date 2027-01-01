"""Trace water reaching the largest predeclared E2 lowland opening.

The final annual G13 budget evaluates a copy of stored water at fixed ice
inventory. Replay it independently, then attribute each unit of slow water
to the first time it reaches a mobile node of the identified central patch.
"""
from pathlib import Path
import argparse
import json
import os

for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy.ndimage import label
from numba import njit

from aquifer import _faces, network, equilibrium
from observer import Survey, baseline, block, snapshot
from storms import succession


def replay(island, supplied):
    """Reconstruct the annual soil recharge and storage change from weather."""
    mesh, soil = island.mesh, island.f
    land = island.last['ocean'] == 0
    area = mesh.area * land
    precip = island.rainN
    potential = np.maximum(.07, .61 - .00022*np.maximum(soil['bed'], 0.))
    cover = soil['sed'] / (soil['sed']+.25)
    loss = (precip * potential / np.hypot(precip, potential) *
            (.45+.55*cover) * np.where(island.last['mode'] == 1, .12, 1.))
    net = np.maximum(0., precip-loss)
    recharge = net * (.18 + .65*cover) / (1.+.4*net)
    tau = .06 + np.minimum(2.5, .35*soil['sed'])
    previous = soil['gw']
    storage = previous + (tau*recharge-previous)*(-np.expm1(-1./tau))
    delta = np.clip(storage, 0., .04+.24*soil['sed']) - previous
    fast = net - recharge
    slow = area * (recharge - delta)
    np.testing.assert_allclose(slow, supplied, rtol=0., atol=1.e-5)
    terms = dict(precip=area*precip, evap=area*loss, fast=area*fast,
                 storage_change=area*delta, slow=slow)
    return terms, float(abs(slow - supplied).max())


@njit
def _trace(p, nb, face, head, fraction, drain, returns, order, target):
    """First-hit fractions on strictly downhill face fluxes.

    Well-mixed outgoing water divides among lower neighbours and local
    return. Boundary traffic totals include re-entry and exclude fixed
    sinks from membership of the target set.
    """
    probability = np.zeros(len(target))
    imported = 0.
    exported = 0.
    for i in order:
        if drain[i]:
            continue
        flow = returns[i]
        hit = 0.
        for e in range(p[i], p[i+1]):
            j = nb[e]
            drop = head[i] - head[j]
            if drop > 0:
                q = face[e] * fraction[i] * drop
                if target[i] and not target[j]:
                    exported += q
                if not target[i] and target[j]:
                    imported += q
                flow += q
                hit += probability[j] * q
        if target[i]:
            probability[i] = 1.
        elif flow > 0:
            probability[i] = hit / flow
    return probability, imported, exported


def trace(net, depth, returns, target):
    if (target & (net.drain != 0)).any() or not target.any():
        raise ValueError('Target must contain mobile land nodes only')
    faces = _faces(net.p, net.nb, net.geometry, net.saturated)
    head = net.bed - depth
    p, inflow, outflow = _trace(net.p, net.nb, faces, head, np.exp(-depth/net.decay),
                               net.drain, returns, np.argsort(head), target)
    if not np.isfinite(p).all() or p.min() < 0. or p.max() > 1.+1.e-12:
        raise ValueError('Invalid flow attribution')
    unique = float(net.source @ p)
    local = float(net.source[target].sum())
    seep = float(returns[target].sum())
    np.testing.assert_allclose(local+inflow, seep+outflow, rtol=1.e-8, atol=1.e-6)
    if unique < local-1.e-6 or unique > local+inflow+1.e-6:
        raise ValueError('First-hit source mismatch')
    return p, dict(local=local, gross_import=inflow, gross_export=outflow,
                   land_seepage=seep, unique_total=unique,
                   external_first_hit=unique-local,
                   residual=abs(local+inflow-outflow-seep))


def run(release, folder, seed):
    print('Tracing', seed, flush=True)
    obj = snapshot(release, seed)
    with np.load(release / str(seed) / 'stage6.npz', allow_pickle=False) as a:
        # Exercise the same in-memory loading path available to the engine.
        obj.f['gw'] = a['f_gw']
        obj.mesh.fw = a['fw']
        for key in ('Qfast', 'ord', 'rec'):
            obj.last[key] = a['l_' + key]
    kw, _ = baseline(obj)
    del _
    net, legacy_error = network(obj)
    terms, discrepancy = replay(obj, net.source)
    print('Annual source verified. Max difference m3/yr', discrepancy, flush=True)
    depth, returned, ledger = equilibrium(net)
    site = dict(kw, depth=depth)
    eco = succession(site, 0., 0.)
    survey = Survey(obj)
    stats = survey.stats(eco)
    e2 = json.loads((folder / f'{seed}-E2.json').read_text())
    if stats['grass60'] != e2['changes']['central']['no_wind']['grass60']:
        raise ValueError('Recalculation failed to reproduce the original 60 m patch')
    mask = survey.low60 & (block(survey.field(eco['grass'])) >= .5)
    lab, count = label(mask, np.ones((3, 3), bool))
    if count < 1:
        raise ValueError('No terrestrial patch')
    footprint = lab == (1+np.argmax(np.bincount(lab.ravel())[1:]))
    x, y = obj.mesh.xy.T
    col = np.floor((x - 7680.)/60.).astype(int)
    row = 383 - np.floor((y - 7680.)/60.).astype(int)
    inside = (col >= 0) & (col < 384) & (row >= 0) & (row < 384)
    nodes = np.zeros(obj.mesh.N, bool)
    nodes[inside] = footprint[row[inside], col[inside]]
    active = nodes & (net.drain == 0)
    probability, water = trace(net, depth, returned, active)
    origin = {k: float(probability @ value) for k, value in terms.items()}
    np.testing.assert_allclose(origin['precip'] - origin['evap'] - origin['fast'] -
                               origin['storage_change'], water['unique_total'], rtol=1.e-8)
    record = dict(seed=seed, legacy_depth_max_error_m=legacy_error,
                  annual_source_max_error_m3yr=discrepancy,
                  island_ledger=ledger,
                  footprint_km2=float(.0036*footprint.sum()),
                  mobile_mesh_area_km2=float(obj.mesh.area[active].sum()*1.e-6),
                  mobile_nodes=int(active.sum()), excluded_outlets=int((nodes & ~active).sum()),
                  patch_budget_m3yr=water, effective_weighted_origin_m3yr=origin)
    (folder / f'{seed}-sources.json').write_text(json.dumps(record, indent=2, allow_nan=False)+'\n')
    print('Annual budget', water, 'weighted origins', origin, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, default=Path('release'))
    parser.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    options = parser.parse_args()
    for development_seed in (281115, 321492):
        run(options.release, options.out, development_seed)
