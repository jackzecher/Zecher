"""Audit effective canopy loss, disturbance clocks and the old gravel proxy."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse
import gc
import json
import resource
import time

import numpy as np

from domain import digest, exposures
from guilds import thermal, fraction, rates, Case
from observer import Field, Survey, snapshot, baseline, kinds, COVERS, block
from measure import B as benchmark
from survey import relief
from test_guilds import fixture, trajectory
from forcing import BETA, DECAY, roots


BINS = np.array([0., 1., 5., 15., 30., 100., 300., 400., 1000., np.inf])
STEPS = (1, 5, 10, 15, 30, 50, 65, 100, 150, 300, 500, 600)


def simple():
    site = fixture()
    ages = {a: trajectory(site, years=a)[0].round(7).tolist() for a in STEPS}
    return dict(benign_forest_shrub_grass_wet=ages,
                below_31cm_on_1m_soil={str(b): roots(1., .31, k) for b,k in zip(BETA, DECAY)})


def endpoint_check(s, cover):
    """Supplement the strict G13 observer with the inclusive B1 definitions.

    The B1 comparison routines use >=2 and <=200 for terrain context, and
    >=0 and <=200 for mixed terrain. Retain both conventions explicitly.
    """
    result = {}
    path = benchmark.ROOT/'controls.npz'
    if digest(path) != '2dffed26df4d07c43f81b528ef81203134f5ed0ebd52c9c561d1f9437d2056cf':
        raise ValueError('B1 controls differ')
    with np.load(path, allow_pickle=False) as archive:
        inputs = dict(archive, simulated=block(s.z))
    for name, z in inputs.items():
        h = np.maximum(0., z.astype(float))
        low = (h>=2.) & (h<=200.) & (benchmark.angles(h, 60.)<8.)
        strict = low & (h>2.) & (h<200.)
        result[name] = dict(ground=benchmark.patches(low, 60),
                            lower_relief=benchmark.patches(low & (relief(h)<=100.), 60),
                            endpoint_cells=int((low & ~strict).sum()))
    g = s.field(cover)
    checks = {}
    for dx, f in ((20, lambda x: x), (60, block)):
        inventory = benchmark.inventory(dict(z=f(s.z), dx=dx, sea=f(s.sea)>.5,
                                             water=f(s.standing), grass=f(g)))
        checks[dx] = {k: inventory[k] for k in ('gentle', 'grass', 'grass_equivalent_km2')}
    return dict(inclusive_context=result, inclusive_grass=checks)


def history(f, island, ids):
    with np.load(f, allow_pickle=False) as z:
        t = z['t']
        if t[-1] != 0. or np.any(np.diff(t) <= 0.):
            raise ValueError('history does not reach the present')
        bed = z['bed'][-2:, ::-1].astype(float)
    m = island.mesh
    # Check registration, including north vs south and half a cell.
    z = Field(m.xy, m.tri, origin=6400., n=320, dx=80.)(island.f['bed'])
    err = abs(z-bed[1])
    delta = bed[1]-bed[0]
    rc = np.floor((m.xy[ids]-6400.)/80.).astype(int)
    col, row = rc[:,0], 319-rc[:,1]
    valid = (col>=0) & (row>=0) & (col<320) & (row<320)
    moved = np.zeros(len(ids), bool)
    moved[valid] = abs(delta[row[valid], col[valid]]) > .20
    # If the alignment check fails, withhold the comparison.
    valid &= err.max() < .01
    return valid, moved, dict(dates=len(t), last_dates=t[-6:].tolist(), last_years=int(-t[-2]),
                              spacing_m=80, max_registration_z_error_m=float(err.max()))


def pressure(site, climate):
    # Repeat the exact V1 hazard disaggregation from the exposures. The
    # atmosphere term available in the final cover file is rounded to float32.
    mean = lambda seq: sum(seq)/len(climate)
    root = mean(fraction(year['tree'], year['active']) for year in climate)
    dry = mean(fraction(year['soil_deficit'], year['active'])**2 for year in climate)
    cold = mean((1.-thermal(y['active'], fraction(y['heat'], y['active']), 94., 6.4))**2
                for y in climate)
    parts = dict(background=np.full(len(root), 1./300.), oxygen=.027*root,
                 shortfall=.012*dry, salt=.030*site.spray, flood=.21*site.flood,
                 wind=site.wind[0], cold=.03*cold)
    total = mean(rates(site, y, Case())[:, 4].copy() for y in climate)
    np.testing.assert_allclose(sum(parts.values()), total, atol=1.e-12, rtol=0.)
    return parts


def effective(occupied, losses):
    if occupied.sum() == 0.:
        return None
    w = occupied/occupied.sum()
    total = sum(losses.values())
    # For comparison with stem loss, calculate an equivalent rate from one
    # year of exposure to the cycle-average cause-specific hazards at each
    # site. Preserve heterogeneity before combining. No replacement occurs
    # in this survival function.
    mortality = -np.expm1(-total)
    component = {key: float(w@(a/total*mortality)) for key, a in losses.items()}
    np.testing.assert_allclose(sum(component.values()), w@mortality, atol=1.e-13, rtol=0.)
    return dict(occupied_km2=float(occupied.sum()), chronic_loss=float(w@mortality),
                causes=component, surviving={age: float(w@np.exp(-age*total))
                                           for age in (5, 30, 100, 300)})


def audit(release, supply, root, seed):
    start = time.monotonic()
    path = root / str(seed)
    raw = release / str(seed)/'stage6.npz'
    primary = json.loads((path/'primary.json').read_text())
    sha = digest(raw)
    if sha != primary['input_sha256'] or digest(path/'cover.npz') != primary['cover_sha256']:
        raise ValueError('wrong stage or vegetation')
    island = snapshot(release, seed)
    kinds_ = kinds.kinds(island)[0]
    args, old = baseline(island)
    del old
    survey = Survey(island)
    with np.load(path/'cover.npz', allow_pickle=False) as cover:
        ids = np.flatnonzero(cover['soil'])
        wind = cover['wind_tree'][ids].astype(float)
        fractions = {k: cover[k][ids].astype(float) for k in COVERS}
        comparison = endpoint_check(survey, cover['grass'])
    valid, moved, archive = history(raw.with_name('stage6-hist.npz'), island, ids)
    with np.load(raw, allow_pickle=False) as z:
        archive['final_step_years'] = (np.diff(z['led'][-5:,0])[::-1]).tolist()
    with np.load(supply/f'{seed}-new.npz', allow_pickle=False) as data:
        if data['input_sha256'].item() != sha:
            raise ValueError('wrong annual atlas')
        q = data['Q'][ids]/31560000.
    area = island.mesh.area[ids]
    native = area/1.e6
    low = survey.weights[ids]
    def take(key):
        return args[key][ids]
    water, grade = take('water'), take('grade')
    channel = np.where(water, 1., np.where(q < .03, 0., np.minimum(
        1., 7.8 * np.sqrt(q/np.maximum(1., area)))))
    sed = np.maximum(take('sediment'), 0.)
    cap = ((1.-channel) * (-np.expm1(-sed/.09)) /
           (1.+np.exp(np.clip((grade-1.08)/.15, -50., 50.))))
    scar = np.rint(take('scarage'))
    burial = np.where(take('overbank') > 0., np.rint(take('floodage')), np.inf)
    recent = np.minimum(scar, burial)
    deposits = take('overbank') > 0.
    site = NS(sed=sed, wind=(wind, np.zeros_like(wind)), spray=take('spray'), flood=take('floodfreq'))
    day = site.flood*365.
    groups = dict(soil=native, contributors60=low, legacy_gravel_fan=native*(kinds_[ids]==8),
                  legacy_floodplain=native*(kinds_[ids]==6), active=native*(q>=.03),
                  one_day_deposit=native*(deposits & (day>=1.)),
                  new_reset=native*(recent==0.), deep_drained=low*(sed>=.50))
    del survey, args, island
    gc.collect()
    use, climate = exposures(root, seed, sha)
    np.testing.assert_array_equal(use, ids)
    groups['deep_drained'] *= (fraction(sum(d['tree'] for d in climate),
                                         sum(d['active'] for d in climate)) < .10)
    losses = pressure(site, climate)
    del climate
    vacancy = fractions['bare']-(1.-cap)
    if vacancy.min() < -1.e-7:
        raise ArithmeticError('open space mismatch')
    result = {}
    for group, w in groups.items():
        total = float(w.sum())
        if total <= 0.:
            result[group] = {'nodes': 0, 'area_km2': 0.}
            continue
        def wm(a):
            return float(w@a/total)
        def histogram(a):
            use = np.isfinite(a) & (w>0.)
            bins = np.histogram(a[use], bins=BINS, weights=w[use])[0]
            missing = float(w[~np.isfinite(a)].sum())
            np.testing.assert_allclose(bins.sum()+missing, total, rtol=1.e-9, atol=1.e-9)
            return dict(area_km2=bins.tolist(), no_record_km2=missing)
        partitions = dict(excluded_channel=wm(channel), unrootable=wm(1.-channel-cap),
                          vacant=wm(vacancy), **{k: wm(a) for k,a in fractions.items() if k!='bare'})
        np.testing.assert_allclose(sum(partitions.values()), 1., atol=1.e-7, rtol=0.)
        result[group] = dict(nodes=int((w>0.).sum()), area_km2=total,
                             area_fractions=partitions, active_km2=float(w@(q>=.03)),
                             exposure_days=wm(day), deposition_km2=float(w@deposits),
                             over_one_day_km2=float(w@(day>=1.)),
                             loose_cover_m=wm(sed), sediment_above_1m_km2=float(w@(sed>=1.)),
                             youngest=histogram(recent), scar=histogram(scar),
                             deposit=histogram(burial), last_coarse_interval_km2=float(w@valid),
                             bed_delta_over_20cm_km2=float(w@(valid & moved)),
                             canopy=effective(w*fractions['forest'], losses))
    record = dict(seed=seed, input_sha256=sha, cover_sha256=primary['cover_sha256'],
                  observer_sha256=digest(Path(__file__)), history=archive, controls=simple(),
                  inclusive_b1=comparison,
                  age_bin_left_years=BINS[:-1].tolist(), groups=result,
                  peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  elapsed_s=round(time.monotonic()-start, 3))
    (path/'clocks.json').write_text(json.dumps(record, indent=1, allow_nan=False)+'\n')
    print(seed, archive, record['peak_kib'], result['legacy_gravel_fan'], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('release', 'supply', 'root'):
        p.add_argument(name, type=Path)
    p.add_argument('seed', type=int)
    audit(**vars(p.parse_args()))
