"""Prepare the native V1 domain. Annual discharge and daily drivers stay distinct."""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import numpy as np

from guilds import GUILDS, neighbourhood, fraction
from forcing import NAMES
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'ecology'))
from observer import snapshot, baseline, check, COVERS
from storms import Weather, Scenario, succession


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inputs(release, supply, seed):
    """Original modern conditions and annual atlas footprint on a private copy."""
    island = snapshot(release, seed)
    sha = digest(release/str(seed)/'stage6.npz')
    kwargs, old = baseline(island)
    with np.load(supply/f'{seed}-new.npz', allow_pickle=False) as f:
        if sha != f['input_sha256'].item():
            raise ValueError('annual aquifer and stage 6 disagree')
        q = f['Q']/31560000.
        if q.min() < 0. or not np.isfinite(q).all():
            raise ValueError('invalid annual flow')
        kwargs['depth'] = f['depth']
    kwargs['submerged'] = np.where(
        q < .03, 0., np.minimum(1., 7.8*np.sqrt(q/np.maximum(island.mesh.area, 1.))))
    return island, kwargs, old, sha


def exposures(root, seed, sha):
    path = root / str(seed)
    report = json.loads((path/'replay.json').read_text())
    if (report['seed'] != seed or report['input_sha256'] != sha or
            report['forcing_sha256'] != digest(HERE/'forcing.py') or
            [r['year'] for r in report['years']] != [3, 4, 5]):
        raise ValueError('stale or incomplete exposure series')
    fields, ids = [], None
    for y in (2, 3, 4):
        with np.load(path/f'exposure-{y}.npz', allow_pickle=False) as data:
            if sha != data['input_sha256'].item() or tuple(data['names']) != NAMES:
                raise ValueError('stale exposures')
            if ids is None:
                ids = data['ids']
            np.testing.assert_array_equal(ids, data['ids'])
            tot = data['totals']
        if tot.shape != (len(ids), len(NAMES)) or not np.isfinite(tot).all() or tot.min() < 0.:
            raise ValueError('invalid exposure archive')
        # Keep annual totals at stored precision. Promote only rate calculations.
        fields.append(dict(zip(NAMES, tot.T.copy())))
    keys = ('active', 'heat', 'soil_deficit', 'flat_active', 'flat_heat',
            'flat_deficit', 'warm', 'warm_sum')
    for data in fields:
        for key in keys:
            data[key] = data[key].astype(float)
    return ids, fields


def prepare(island, kwargs, seed, sha, source, paired=False):
    """Annual E1 storm term, fixed land geometry, active daily soil support."""
    m = island.mesh
    _, storm = next(Weather(island).hazards({'atlas': Scenario()}))
    reference = succession(kwargs, *storm) if paired else None
    ids, climate = exposures(source, seed, sha)
    required = np.flatnonzero((island.last['ocean'] == 0) & (island.last['mode'] == 0))
    np.testing.assert_array_equal(ids, required)
    def field(name):
        return kwargs[name][ids]
    sed = np.maximum(field('sediment'), 0.)
    # Substrate and cliff footing follow the inherited microsite opportunity.
    rooted = -np.expm1(-sed/.09)
    footing = 1./(1.+np.exp(np.clip((field('grade')-1.08)/.15, -50., 50.)))
    capacity = np.where(field('water'), 0., 1.-field('submerged'))*rooted*footing
    if not np.isfinite(capacity).all() or capacity.min() < 0. or capacity.max() > 1.:
        raise ArithmeticError('invalid site capacity')
    site = NS(ids=ids, n=m.N, elevations=field('elevation'), area=m.area[ids],
              north=field('northness'), grade=field('grade'), xy=m.xy[ids],
              capacity=capacity, sed=sed, spray=field('spray'), flood=field('floodfreq'),
              depth=field('depth'),
              scar=field('scarage'), burial=field('floodage'), deposited=field('overbank') > 0.,
              wind=tuple(x[ids] for x in storm), exposures=climate,
              kernel=neighbourhood(ids, m.area, m.p, m.nb, m.L),
              excluded=kwargs['water'] | (kwargs['submerged'] >= 1.))
    for field_ in (site.spray, site.flood):
        if not np.isfinite(field_).all() or field_.min() < 0. or field_.max() > 1.:
            raise ValueError('invalid stress')
    return site, reference


def summary(site):
    def mean(name):
        return sum(a[name].astype(float) for a in site.exposures)/len(site.exposures)
    days = mean('active')
    return dict(rain=mean('rain'), snow_days=mean('snow'), grow_days=days,
                grow_temp=fraction(mean('heat'), days), dry=fraction(mean('soil_deficit'), days),
                root_wet=fraction(mean('tree'), days), saturated=fraction(mean('saturated'), days),
                gw_m=mean('water_depth')/365., wind_tree=site.wind[0])


def expand(site, partial, dtype=float):
    if partial.shape != (len(site.ids),):
        raise ValueError('wrong soil support')
    a = np.zeros(site.n, dtype=dtype)
    a[site.ids] = partial
    return a


def full_cover(site, x):
    cover = {key: expand(site, x[:, k]) for k, key in enumerate(GUILDS)}
    cover['bare'] = 1.-sum(cover.values())
    check(cover, {'water': site.excluded, 'submerged': np.zeros(site.n)})
    if np.any(x.sum(axis=1) > site.capacity+1.e-12):
        raise ArithmeticError('canopy occupies a non-terrestrial area')
    return cover


def export(path, sha, site, cover, verify=False):
    # Explicit validity mask for the additional native climate attributes.
    data = dict(input_sha256=sha, soil=expand(site, np.ones(len(site.ids), bool), 'u1'))
    for name in COVERS:
        data[name] = cover[name].astype('<f4')
    for name, partial in summary(site).items():
        data[name] = expand(site, partial, '<f4')
    np.testing.assert_allclose(sum(data[k].astype(float) for k in COVERS), 1.,
                               atol=1.e-7, rtol=0.)
    if not verify:
        tmp = path.with_suffix('.part.npz')
        np.savez_compressed(tmp, **data)
        tmp.replace(path)
    with np.load(path, allow_pickle=False) as z:
        if set(z.files) != set(data):
            raise ValueError('wrong V1 field list')
        for key in data:
            np.testing.assert_array_equal(data[key], z[key])
    return digest(path)
