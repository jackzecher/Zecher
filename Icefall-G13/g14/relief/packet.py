"""Independently replayable caliper matching. Do not distribute the key to reviewers."""
from argparse import ArgumentParser
from pathlib import Path
import json
import secrets
import shutil

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

from fields import (CONTROL, DX, HERE, INPUTS, NOTICE, ROOT, SCRATCH, SEEDS,
                    azimuthal_shade, caption, cell_center, checksum, digest, font,
                    load_fields, save_json)

TOL = np.array([.035, .035, 4.5, .30])
LEVELS = ((333, 1), (83, 1), (17, 2))
PER_PAGE = 8
CANDIDATE_FEATURES = ['positive_fraction', 'gentle_positive_fraction',
                      'positive_mean_slope_deg', 'log_positive_sd_m']


def candidates(z, n):
    coord = np.array([25]) if n == 333 else np.arange(0, len(z) - n + 1, 4)
    y, x = np.meshgrid(coord, coord, indexing='ij')
    y, x = y.ravel(), x.ravel()

    def area(a):
        cs = np.pad(a.astype(float), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        return cs[y+n, x+n] - cs[y, x+n] - cs[y+n, x] + cs[y, x]

    slope = np.rad2deg(np.arctan(np.hypot(*np.gradient(z, DX))))
    k = area(z > 0)
    safe = np.maximum(k, 1)
    feat = np.column_stack([k / (n*n), area((z > 0) & (slope < 8)) / safe,
                            area((z > 0) * slope) / safe,
                            .5 * np.log(np.maximum(1., area(z*z) / safe
                                                   - (area(z) / safe)**2))])
    ok = k >= .55 * n * n
    return np.column_stack([y, x])[ok], feat[ok]


def available(key, table, mixed, n, occupied):
    coords, f = table[key]
    allowed = (f[:, 0] < 1) == mixed
    free = allowed.copy()
    for src, top, left, size in occupied:
        if src == key:
            free &= ((coords[:, 0] + n <= top) | (coords[:, 0] >= top + size)
                     | (coords[:, 1] + n <= left) | (coords[:, 1] >= left + size))
    return int(allowed.sum()), coords[free], f[free]


def select(key, n, mixed, table, occupied, rng, pair_number):
    count, coords, f = available(key, table, mixed, n, occupied)
    control = []
    sources = []
    for src in CONTROL:
        _, ij, features = available(src, table, mixed, n, occupied)
        control.append((ij, features))
        sources.extend([src] * len(ij))

    info = dict(source=key, n=n, mixed=bool(mixed), candidates=count,
                remaining=len(f), allowed_controls=len(sources), eligible=0, pair=None)
    if not len(f) or not len(sources):
        return info, []
    ctrl_ij, ref = [np.vstack(v) for v in zip(*control)]
    tree = cKDTree(ref / TOL)
    dist, _ = tree.query(f / TOL, p=np.inf, workers=1,
                         distance_upper_bound=1.+1e-10)
    eligible = np.flatnonzero(np.isfinite(dist))
    info['eligible'] = len(eligible)
    if not len(eligible):
        return info, []
    i = int(rng.choice(eligible))
    near = np.asarray(tree.query_ball_point(f[i] / TOL, 1.+1e-10, p=np.inf,
                                            workers=1, return_sorted=True))
    cost = np.sum(((f[i] - ref[near]) / TOL)**2, axis=1)
    j = near[np.argmin(cost)]
    if np.any(abs(f[i] - ref[j]) > TOL + 1e-10):
        raise ValueError('Out-of-caliper pair')
    info.update(pair=pair_number, control_options=len(near), delta=(f[i] - ref[j]).tolist())
    sites = []
    for src, (r, c), values in [(key, coords[i], f[i]), (sources[j], ctrl_ij[j], ref[j])]:
        r, c = int(r), int(c)
        sites.append(dict(source=src, n=n, model=src in SEEDS, pair=pair_number,
                          top_left_rc=[r, c], features=values.tolist(),
                          center_en_m=cell_center(src, r+n//2, c+n//2)))
        occupied.append((src, r, c, n))
    return info, sites


def draw(fields, rng):
    occupied, log, sites = [], [], {}
    pair_number = 1
    for n, rounds in LEVELS:
        table = {key: candidates(z, n) for key, z in fields.items()}
        sites[n] = []
        for _ in range(rounds):
            strata = [(s, mixed) for s in SEEDS for mixed in (False, True)]
            if n == 333:
                strata = [(s, mixed) for s, mixed in strata if len(table[s][1])
                          and (table[s][1][0, 0] < 1) == mixed]
                for s in SEEDS:
                    if not len(table[s][1]):
                        log.append(dict(source=s, n=n, candidates=0, remaining=0,
                                        eligible=0, pair=None, reason='below 55% positive'))
            for pos in rng.permutation(len(strata)):
                s, mixed = strata[pos]
                attempt, selected = select(s, n, mixed, table, occupied, rng, pair_number)
                log.append(attempt)
                if selected:
                    sites[n].extend(selected)
                    pair_number += 1
    return log, sites


def orient(z, record):
    r, c = record['top_left_rc']
    n = record['n']
    a = z[r:r+n, c:c+n]
    if record['mirror']:
        a = np.fliplr(a)
    return np.rot90(a, k=record['turns_ccw'])


def render_page(out, fields, ids, n):
    side = 342 if n >= 83 else 272
    pad, gap = 22, 8
    step = 2 * side + gap + pad
    width = 2 * step + pad
    rows = (len(ids)+1)//2
    line = side + 48
    img = Image.new('RGB', (width, 82 + rows * line + 112), '#f3f5f5')
    pen = ImageDraw.Draw(img)
    pen.text((pad, 10), f'{n * DX / 1000:.2f} km squares     /     {n} × {n} samples at 60 m',
             '#132b3a', font=font(24))
    pen.text((pad, 46), 'Two views per location     •     Light azimuths 315° and 65°'
             '     •     40° elevation     •     1× relief     •     Navy at or below zero',
             '#405f71', font=font(16))
    for i, (label, rec) in enumerate(ids.items()):
        z = orient(fields[rec['source']], rec)
        rec['surface_sha256'] = checksum(z)
        x, y = pad + (i % 2) * step, 82 + (i // 2) * line
        pen.text((x, y), label, '#113d54', font=font(19))
        for j, az in enumerate((315., 65.)):
            view = azimuthal_shade(z, az).resize((side, side), Image.Resampling.BILINEAR)
            img.paste(view, (x + j * (side+gap), y + 28))
    end = caption(pen, pad, 82 + rows * line, width - 2*pad, NOTICE +
                  ' Changes include reprojection, averaging, cropping, orientation,'
                  ' shading and bilinear display enlargement.')
    if end > img.height:
        raise ValueError('Truncated attribution')
    img.crop((0, 0, width, end + 14)).save(out)


def previous_overlap(records):
    previous = json.loads((ROOT / 'evidence/validation/blind/scores.json').read_text())['records']
    mask = {s: np.zeros((384, 384), bool) for s in CONTROL+SEEDS}
    for label, rec in previous.items():
        r, c = rec['top_left_rc']
        n = int(label[:-1]) // DX
        mask[rec['source']][r:r+n, c:c+n] = True
    for rec in records.values():
        r, c = rec['top_left_rc']
        n = rec['n']
        rec['prior_overlap_fraction'] = float(mask[rec['source']][r:r+n, c:c+n].mean())


def generate(out, seeds):
    blind = out / 'blind'
    if (out/'key.json').exists() or blind.exists():
        raise FileExistsError('Use a fresh directory. Never overwrite a blind draw.')
    fields = load_fields()
    log, sites = draw(fields, np.random.default_rng(seeds[0]))
    display = np.random.default_rng(seeds[1])
    blind.mkdir(parents=True)
    shutil.copyfile(HERE/'RATE.md', blind/'RATE.md')
    records = {}
    for n, group in sites.items():
        order = display.permutation(len(group))
        for start in range(0, len(group), PER_PAGE):
            items = {}
            for i in range(start, min(start + PER_PAGE, len(group))):
                rec = group[order[i]]
                rec.update(turns_ccw=int(display.integers(4)), mirror=bool(display.integers(2)))
                items[f'R{n * DX}-{i+1:02d}'] = rec
            render_page(blind / f'{n*DX}m-{start//PER_PAGE+1}.png', fields, items, n)
            records.update(items)
    previous_overlap(records)
    key = dict(records=records, attempts=log, features=CANDIDATE_FEATURES,
               rng_seeds=list(seeds), inputs=INPUTS, calipers=TOL.tolist())
    save_json(out / 'key.json', key)
    lock = {p.name: digest(p) for p in sorted(blind.iterdir())}
    lock.update({p.name: digest(p) for p in (out/'key.json', HERE/'PROTOCOL.md', HERE/'fields.py',
                                            HERE/'packet.py')})
    save_json(out / 'lock.json', lock)
    print(f'{len(records)} anonymous entries. Private key digest {lock["key.json"]}.')


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--out', type=Path, default=SCRATCH)
    p.add_argument('--replay-key', type=Path, help='Private prior draw to regenerate in --out')
    args = p.parse_args()
    state = (json.loads(args.replay_key.read_text())['rng_seeds'] if args.replay_key
             else [secrets.randbits(64), secrets.randbits(64)])
    generate(args.out, state)
