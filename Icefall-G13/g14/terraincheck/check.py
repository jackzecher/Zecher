"""Independent final-state observations. Run from Icefall-G13 after g14/fabric/score.py."""
import argparse
import csv
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np
from scipy import ndimage as ndi

from sites import records
from terrain import SEEDS, MOUNTAINS, condition, interiors, observe, setback, summarize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT/'runs/g14-fabric'
OUT = ROOT/'runs/g14-terraincheck'
sys.path.insert(0, str(ROOT/'g14/relief'))
sys.path.insert(0, str(ROOT/'validation'))
from fields import digest, checksum, load_fields, cell_center, save_json
from measure import Field
from plates import render


def recover(label, seed, original, folder):
    """Reproject authoritative geometry at 20 m, then check aggregation and run identity."""
    part = STUDY/label
    path = folder / str(seed) / 'stage6.npz'
    score = json.loads((part/'score.json').read_text())
    sha = digest(path)
    expected_world = (ROOT if original is not None else STUDY/'build')/'engine/world.py'
    if score['engine_world_sha256'] != digest(expected_world):
        raise ValueError(f'wrong scoring build {label}')
    if (score['seed'] != seed or score['stages'][-1]['sha256'] != sha
            or len(score['stages']) != 6):
        raise ValueError(f'inconsistent stage metadata {label}')
    with np.load(part/'support.npz', allow_pickle=False) as data:
        z = data['z']
        if (data['dx'].item() != 60 or z.shape != (384, 384)
                or checksum(z) != score['final']['elevation_sha256']):
            raise ValueError(f'inconsistent grid {label}')
    with np.load(path, allow_pickle=False) as state:
        if tuple(state[k].item() for k in ('seed', 't', 'level', 'step', 'pitch')) != (seed,0,1,865,20):
            raise ValueError(f'unexpected terminal state {label}')
        project = Field(state['xy'], state['tri'], origin=7680., n=1152, dx=20.)
        bed = state['f_bed']
        lake = (state['l_ocean'] != 1) & (state['l_mode'] == 2)
        fine = np.where(project(lake) > .5, project(np.where(lake, state['l_w'], bed)), project(bed))
    if not np.array_equal(z, fine.reshape(384, 3, 384, 3).mean((1, 3))):
        raise ValueError(f'20 m projected heights disagree with 60 m grid {label}')
    raw = np.maximum(z, 0.)
    if original is not None and not np.array_equal(raw, original):
        raise ValueError(f'G13 elevation changed {label}')
    return raw, np.maximum(fine, 0.), dict(stage_sha256=sha, projected_sha256=checksum(fine),
                                           support_sha256=checksum(z),
                                           scored_world_sha256=score['engine_world_sha256'])


def dump(path, rows):
    fields = dict.fromkeys(k for row in rows for k in row)
    with path.open('w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def sources():
    return {k:digest(HERE/k) for k in ('PLAN.md','FOLLOWUP.md','LENGTH.md')}


def verified(seeds, out):
    audit = json.loads((out/'inputs.json').read_text())
    if audit['plans_sha256'] != sources():
        raise ValueError('plan changed')
    originals = load_fields()
    grids = {k:originals[k] for k in MOUNTAINS+('Haast',)}
    for seed in seeds:
        for version in ('G13','F1'):
            key = f'{version}-{seed}'
            with np.load(STUDY/key/'support.npz',allow_pickle=False) as src:
                if checksum(src['z']) != audit['fields'][key]['support_sha256']:
                    raise ValueError('unverified surface')
                grids[key] = np.maximum(0.,src['z'])
    return grids


def audit(seeds, release, out):
    start = time.perf_counter()
    out.mkdir(exist_ok=True, parents=True)
    originals = load_fields()
    small, large, hashes = {}, {}, {}
    table, low, weighted, peaks = [], [], [], []

    def process(name, z, dx, sigma=0):
        g = observe(ndi.gaussian_filter(z, sigma/dx) if sigma else z, dx)
        tag = dict(field=name, pitch_m=dx, blur_m=sigma)
        table.extend(dict(tag, **row) for row in summarize(g, dx))
        low.append(dict(tag, **interiors(g.low, setback(z.shape, 960//dx), dx)))
        if dx == 60 and not sigma:
            small[name] = g
            for r, c in np.argwhere(g.high & (g.hi >= 60)):
                peaks.append(dict(field=name, row=r, col=c, height=g.z[r, c],
                                  lower=g.lo[r,c], upper=g.hi[r,c]))

    for key in MOUNTAINS + ('Haast',):
        z = originals[key]
        hashes[key] = dict(clipped_sha256=checksum(z))
        process(key, z, 60)
        process(key, z, 60, 60)
        print(key, flush=True)
    for seed in seeds:
        pair = {k: small[k] for k in MOUNTAINS}
        for version in ('G13', 'F1'):
            key = f'{version}-{seed}'
            raw, fine, hashes[key] = recover(key, seed, originals[str(seed)] if version=='G13' else None,
                                             release if version=='G13' else STUDY/'output')
            large[key] = fine
            process(key, raw, 60)
            pair[key] = small[key]
            process(key, raw, 60, 60)
            process(key, fine, 20)
            print(key, flush=True)
        weighted.extend(condition(pair, f'G13-{seed}'))
    sites = list(records(small, seeds, cell_center))
    for name, data in [('metrics', table), ('interiors', low), ('conditioned', weighted),
                       ('summits', peaks), ('sites', sites)]:
        dump(out/f'{name}.csv', data)
    render(sites, seeds, small, large, out)
    save_json(out/'inputs.json', dict(plans_sha256=sources(), fields=hashes))
    print('observation seconds', round(time.perf_counter()-start, 2),
          'peak RSS KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--release', type=Path, default=ROOT/'../../G13/release')
    p.add_argument('--seed', type=int, choices=SEEDS)
    arg = p.parse_args()
    audit([arg.seed] if arg.seed else SEEDS, arg.release, OUT / (str(arg.seed) if arg.seed else 'full'))
