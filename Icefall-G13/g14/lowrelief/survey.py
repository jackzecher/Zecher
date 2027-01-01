#!/usr/bin/env python3
"""L1. Compact lowland summaries. Does not run the generator or alter an island."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
from scipy import ndimage as ndi

SEEDS = (281115, 321492)
BREAKS = (2, 4, 6, 8, 12, 20)
LABELS = ('native', 'plateau_out', 'coarse')


def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def verify(test, why):
    if not test:
        raise ValueError(why)


def angles(z, pitch):
    dy, dx = np.gradient(z, pitch)
    return np.rad2deg(np.arctan(np.hypot(dx, dy)))


def sample(root, seed, stage):
    """Reproduce the original 20 m projection, excluding only the cropped outer 64 pixels."""
    verify(seed in SEEDS, 'development seeds only')
    sys.path.insert(0, str(root.resolve()/'validation'))
    import measure
    verify(Path(measure.__file__).resolve() == root.resolve()/'validation/measure.py', 'wrong observer')
    with np.load(stage, allow_pickle=False) as a:
        verify(int(a['seed']) == seed and float(a['t']) == 0 and float(a['pitch']) == 20,
               'wrong seed, date or native pitch')
        project = measure.Field(a['xy'], a['tri'], origin=7680., n=1152, dx=20.)
        lake = (a['l_ocean'] != 1) & (a['l_mode'] == 2)
        bed = a['f_bed']
        wet = project(lake) > .5
        z20 = np.where(wet, project(np.where(lake, a['l_w'], bed)), project(bed))
        meta = dict(seed=seed, step=int(a['step']), stage_sha256=digest(stage),
                    observer_sha256=digest(Path(measure.__file__)))
    z = z20.reshape(384, 3, 384, 3).mean(axis=(1, 3))
    verify(np.array_equal(angles(np.maximum(z, 0.), 60), measure.B.angles(np.maximum(z, 0.), 60)),
           'slope estimator drift')
    return z, wet[1::3, 1::3].copy(), meta


def inset(shape, pad):
    mask = np.zeros(shape, dtype=bool)
    mask[pad:-pad, pad:-pad] = True
    return mask


def count_square(mask, radius):
    return np.rint(ndi.uniform_filter(mask.astype(float), 2*radius+1, mode='constant')
                   * (2*radius+1)**2).astype(np.int32)


def parent(z, pitch):
    a, b = 480//pitch, 1440//pitch
    size = (2*b+1)**2-(2*a-1)**2

    def share(mask):
        return (count_square(mask, b)-count_square(mask, a-1))/size

    high, low = share(z > 200), share(z < 2)
    k = np.searchsorted((20, 60, 120), z, side='right')
    h = (high > 0).astype(int)+(high >= .1)+(high >= .4)
    l = (low > 0).astype(int)+(low >= .25)
    return high, low, 100*k+10*h+l


def plane(z):
    """Exact ordinary least-squares RMS. The 25-point basis 1, x, y is orthogonal."""
    mean = ndi.uniform_filter(z, 5)
    variance = ndi.uniform_filter(z*z, 5) - mean*mean
    c = np.arange(-2., 3.)
    dx = ndi.correlate(z, np.tile(c, (5, 1)))/50
    dy = ndi.correlate(z, np.tile(c[:, None], (1, 5)))/50
    return np.sqrt(np.maximum(0., variance - 2*(dx*dx + dy*dy)))


def plateau(z):
    constant = (ndi.maximum_filter(z, 3) - ndi.minimum_filter(z, 3)) <= .05
    return ndi.maximum_filter(constant, 3)


def histogram(index, mask):
    return np.bincount(index[mask], minlength=len(BREAKS)+1).tolist()


def extent(bins, eligible):
    gentle = eligible & (bins < 4)
    cc, _ = ndi.label(gentle, structure=np.ones((3, 3)))
    outer = ndi.distance_transform_edt(np.pad(gentle, 1))[1:-1, 1:-1]
    interior = inset(gentle.shape, 16)
    return dict(counts=histogram(bins, eligible),
                largest=int(np.bincount(cc.ravel())[1:].max(initial=0)),
                wide=int((outer > 4).sum()), inset=int((gentle & interior).sum()),
                inset_wide=int(((outer > 4) & interior).sum()))


def block_hex(mask):
    """Set bit (16r+c) for every occupied 1,440 m block in this stratum."""
    side = len(mask)//16
    block = mask.reshape(16, side, 16, side).any(axis=(1, 3))
    return format(sum(1 << int(i) for i in np.flatnonzero(block)), 'x')


def strata(z, case):
    verify(case in LABELS, 'unknown sensitivity')
    if case == 'coarse':
        z = z.reshape(192, 2, 192, 2).mean(axis=(1, 3))
    pitch = 120 if case == 'coarse' else 60
    grad = angles(z, pitch)
    bins = np.searchsorted(BREAKS, grad, side='right')
    ok = (z >= 2) & (z <= 200) & inset(z.shape, 1440//pitch)
    if case == 'plateau_out':
        ok &= ~plateau(z)
    _, _, context = parent(z, pitch)
    if case == 'native':
        rms = plane(z)
        allowed = ndi.minimum_filter(z, 5) >= 2
    rows = {}
    for k in np.unique(context[ok]):
        mask = ok & (context == k)
        row = dict(n=histogram(bins, mask), blocks=block_hex(mask))
        if case == 'native':
            row['plane'] = {}
            for band in (2, 3, 4):
                sub = mask & allowed & (bins == band)
                if sub.any():
                    row['plane'][str(band)] = [int(sub.sum()), round(float(rms[sub].sum()), 6),
                                                block_hex(sub)]
        rows[f'{int(k):03}'] = row
    return rows


def summarize(z, wet, name, meta):
    z = np.asarray(z, dtype=float)
    verify(z.shape == (384, 384) and np.isfinite(z).all(), 'bad input')
    verify(re.fullmatch(r'[A-Za-z0-9_-]{1,32}', name), 'bad label')
    land = np.maximum(0., z)
    bins = np.searchsorted(BREAKS, angles(land, 60), side='right')
    out = dict(protocol='L1', name=name, meta=meta,
               surface_sha256=sha256(z.astype('<f8').tobytes()).hexdigest(),
               context=extent(bins, (z >= 2) & (z <= 200)))
    if wet is not None:
        verify(wet.shape == z.shape and wet.dtype == bool, 'invalid pond flags')
        out['dry'] = extent(bins, (z > 0) & (z < 200) & ~wet)
    for case in LABELS:
        out[case] = strata(land, case)
    return out


def save(target, obj):
    target.parent.mkdir(exist_ok=True, parents=True)
    with target.open('x', encoding='utf-8') as f:
        json.dump(obj, f, allow_nan=False, separators=(',', ':'))
        f.write('\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path, help='Icefall-G13 directory')
    cli.add_argument('seed', type=int, choices=SEEDS)
    cli.add_argument('name', help='short run label')
    cli.add_argument('stage', type=Path, help='stage6.npz')
    cli.add_argument('output', type=Path, help='new JSON file')
    args = cli.parse_args()
    z, wet, meta = sample(args.root, args.seed, args.stage)
    meta['survey_sha256'] = digest(Path(__file__))
    data = summarize(z, wet, args.name, meta)
    save(args.output, data)
    print(args.name, 'dry km² by slope bin', [round(n*.0036, 2) for n in data['dry']['counts']])
