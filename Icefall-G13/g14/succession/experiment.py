"""V1 annual succession. Default runs the primary and all controls sequentially."""
from pathlib import Path
import argparse
import gc
import json
import resource
import time
import numpy as np

from domain import HERE, inputs, prepare, full_cover, export, digest
from guilds import Case, simulate
from observer import Survey, COVERS, block
import survey

CONTROLS = {
    'no_wind': Case(wind=False),
    'no_history': Case(history=False),
    'midpoint': Case(midpoint=True),
    'no_flood': Case(flood=False),
    'no_snow': Case(light='no_snow'),
    'no_cold': Case(light='no_cold'),
    'no_aeration_cost': Case(aeration=0.),
    'half_aeration_cost': Case(aeration=.5),
    'deep_roots': Case(deep=True),
    'annual_head': Case(annual_head=True),
    'growth_forms': Case(growth_forms=True),
    'no_deficit': Case(dry=False),
    'uniform_rain': Case(light='uniform_rain'),
    'no_local': Case(arrival='background'),
    'seed_saturation': Case(arrival='saturated'),
    'no_woody_overgrowth': Case(shade=False),
    'no_salt': Case(salt=False),
    'longer': Case(years=600),
    'half_step': Case(substeps=2),
}


def memory():
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def write(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=1, allow_nan=False)+'\n')
    tmp.replace(path)


def timing(start, cpu):
    return dict(wall_s=round(time.monotonic()-start, 3),
                cpu_s=round(time.process_time()-cpu, 3), peak_kib=memory())


def identity(seed, sha):
    names = ('domain.py', 'experiment.py', 'forcing.py', 'guilds.py', 'survey.py',
             '../ecology/observer.py', '../ecology/storms.py', '../ecology/stability.py')
    return dict(seed=seed, input_sha256=sha,
                source_sha256={name: digest(HERE/name) for name in names})


def paired(s, ref, cover):
    """Differences in continuous fractions and label flips over eligible land."""
    fields = {k: float(s.weights@abs(cover[k]-ref[k])) for k in COVERS}
    a, b = s.field(ref['grass']), s.field(cover['grass'])
    flips = s.low60 & ((block(a) >= .50) != (block(b) >= .50))
    return dict(abs_change_km2=fields, grass_changed60_km2=float(flips.sum()*.0036),
                max_native_grass_delta=float(abs(cover['grass']-ref['grass']).max()))


def main(release, supply, source, seed, mode, cases):
    t0, c0 = time.monotonic(), time.process_time()
    dest = source / str(seed)
    result = dest/'cover.npz'
    island, kwargs, old, sha = inputs(release, supply, seed)
    tag = identity(seed, sha)
    print(seed, 'loaded', timing(t0, c0), flush=True)
    survey_active = mode != 'verify'
    do_primary = mode in ('all', 'primary')
    saved = {}
    if survey_active:
        s = Survey(island)
        s.reproduce(seed, old)
        saved['legacy'] = survey.screens(s, old)
        old_forest = old['forest']
        print(seed, 'reproduced G13', memory(), flush=True)
    del old
    site, annual = prepare(island, kwargs, seed, sha, source, paired=do_primary)
    del island, kwargs
    gc.collect()
    print(seed, 'domain ready', timing(t0, c0), flush=True)
    if mode == 'verify':
        x, _ = simulate(site)
        checks = export(result, sha, site, full_cover(site, x), verify=True)
        write(dest/'verify.json', dict(**tag, cover_sha256=checks, timing=timing(t0, c0)))
        print(seed, 'bitwise equal without survey', checks, timing(t0, c0), flush=True)
        return
    if do_primary:
        points = survey.locations(site)
        saved['annual'] = survey.screens(s, annual)
        atlas_forest, atlas_grass = annual['forest'], annual['grass']
        del annual
        t1, c1 = time.monotonic(), time.process_time()
        x, history = simulate(site, keep=30)
        run = timing(t1, c1)
        cover = full_cover(site, x)
        h = export(result, sha, site, cover)
        print(seed, 'primary model', run, h, flush=True)
        saved['primary'] = survey.screens(s, cover)
        saved['structure'] = survey.persistence(s, site, history, cover, atlas_grass,
                                                old_forest, atlas_forest)
        del history, x, atlas_grass, atlas_forest
        saved['support'] = survey.terrain_bands(s, site, cover, points)
        saved['context'] = survey.comparator(s)
        del cover
        write(dest/'primary.json', dict(**tag, cover_sha256=h, primary_model=run,
                                         settings=vars(Case()), **saved, timing=timing(t0, c0)))
        print(seed, 'primary measured', saved['primary']['grass60'], timing(t0, c0), flush=True)
    del old_forest
    if mode == 'primary':
        return
    primary = json.loads((dest/'primary.json').read_text())
    if any(primary[k] != v for k, v in tag.items()) or digest(result) != primary['cover_sha256']:
        raise ValueError('stale primary experiment')
    with np.load(result, allow_pickle=False) as z:
        ref = {k: z[k].astype(float) for k in COVERS}
    del primary
    for name in cases or CONTROLS:
        t1, c1 = time.monotonic(), time.process_time()
        case = CONTROLS[name]
        x, _ = simulate(site, case)
        run = timing(t1, c1)
        cover = full_cover(site, x)
        scores = survey.screens(s, cover)
        # Pair against the same archived 32-bit precision even for an exact null.
        rounded = {k: a.astype('<f4').astype(float) for k, a in cover.items()}
        changes = paired(s, ref, rounded)
        changes['bitwise_nodes_changed'] = int(np.logical_or.reduce(
            [rounded[k] != ref[k] for k in COVERS]).sum())
        del cover, x, rounded
        write(dest/f'{name}.json', dict(**tag, case=name, settings=vars(case),
                                         model=run, screens=scores, paired=changes,
                                         timing=timing(t1, c1)))
        print(seed, name, scores['grass60']['km2'], timing(t1, c1), flush=True)
    print(seed, 'all requested runs complete', timing(t0, c0), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('release', 'supply', 'source'):
        parser.add_argument(key, type=Path)
    parser.add_argument('seed', type=int, choices=(281115, 321492))
    parser.add_argument('--mode', choices=('all', 'primary', 'controls', 'verify'), default='all')
    parser.add_argument('--cases', nargs='+', choices=tuple(CONTROLS))
    main(**vars(parser.parse_args()))
