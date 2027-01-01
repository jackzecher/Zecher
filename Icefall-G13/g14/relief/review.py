"""Seal three independent ratings before revealing any sites or computing statistics."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from statistics import mean, median

import numpy as np
from PIL import Image, ImageDraw

from fields import (DX, HERE, NOTICE, SCRATCH, azimuthal_shade, caption, cell_center,
                    checksum, digest, font, load_fields, save_json)
from packet import LEVELS, orient

HEADER = ['id', 'naturalness', 'quality', 'call', 'confidence', 'observations']
AXES = ('naturalness', 'quality')


def read_votes(p):
    result = {}
    with p.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.DictReader(f, strict=True)
        if rows.fieldnames != HEADER:
            raise ValueError(f'Expected {HEADER} in {p}')
        for row in rows:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'Missing or extra column in {p}, line {rows.line_num}')
            row = {k: v.strip() for k, v in row.items()}
            label = row.pop('id')
            if label in result:
                raise ValueError(f'Duplicate {label} in {p}')
            for name in AXES:
                row[name] = int(row[name])
                if not 1 <= row[name] <= 5:
                    raise ValueError(f'Invalid {name} on {label} in {p}')
            row['call'] = row['call'].lower()
            row['confidence'] = float(row['confidence'].removesuffix('%'))
            if row['call'] not in ('real', 'generated') or not 50 <= row['confidence'] <= 100:
                raise ValueError(f'Invalid call or confidence for {label} in {p}')
            result[label] = row
    if not result:
        raise ValueError(f'No votes in {p}')
    return result


def freeze(out, paths):
    if len(paths) < 3 or len({p.resolve() for p in paths}) != len(paths):
        raise ValueError('At least three distinct reviewer files are required.')
    hashes = {p.name: digest(p) for p in paths}
    if len(hashes) != len(paths) or len(set(hashes.values())) != len(paths):
        raise ValueError('Repeated reviewer filename or identical submission.')
    reviews = {p.name: read_votes(p) for p in paths}
    if any(digest(p) != hashes[p.name] for p in paths):
        raise ValueError('A rating file changed during submission.')
    reference = set(reviews[paths[0].name])
    if any(set(vote) != reference for vote in reviews.values()):
        raise ValueError('Reviewer identifiers disagree. Keep the key sealed.')
    lock = json.loads((out/'lock.json').read_text())
    for name, expected in lock.items():
        path = (out/'blind'/name if name.endswith('.png') or name == 'RATE.md'
                else out/name if name == 'key.json' else HERE/name)
        if digest(path) != expected:
            raise ValueError(f'Lock mismatch for {name}')
    # Only check the list of IDs before sealing. Never echo sites on a failed submission.
    if reference != set(json.loads((out/'key.json').read_text())['records']):
        raise ValueError('Incomplete or incorrect anonymous identifier set.')
    seal = dict(key_sha256=lock['key.json'], reviews=hashes)
    stamp = out/'reviews.lock.json'
    if stamp.exists():
        if json.loads(stamp.read_text()) != seal:
            raise ValueError('Existing reviewer seal differs.')
    else:
        with stamp.open('x') as f:
            f.write(json.dumps(seal, indent=2, sort_keys=True) + '\n')
    return reviews


def aggregate(records, votes):
    group = {}
    pairs = {}
    for kind, expected in [('generated', True), ('real', False)]:
        labels = [label for label in records if records[label]['model'] == expected]
        selected = [v[label] for v in votes.values() for label in labels]
        summary = {'sites': len(labels), 'ratings': len(selected),
                   'correct_calls': sum(v['call'] == kind for v in selected)}
        for axis in AXES:
            values = [v[axis] for v in selected]
            summary[axis+'_median'] = median(values)
            summary[axis+'_mean'] = mean(values)
            summary[axis+'_histogram_1_to_5'] = [values.count(i) for i in range(1, 6)]
        group[kind] = summary
        for label in labels:
            pairs.setdefault(records[label]['pair'], {})[kind] = label
    # Compare integer totals so a difference of exactly -0.5 stays inside the boundary.
    gap_sum = sum(v[pair['generated']]['naturalness'] - v[pair['real']]['naturalness']
                  for pair in pairs.values() for v in votes.values())
    ntot = len(pairs)*len(votes)
    fails = [axis+'_median' for axis in AXES if group['generated'][axis+'_median'] < 4]
    if 2 * gap_sum < -ntot:
        fails.append('naturalness_mean_gap')
    for pair in pairs.values():
        for axis in AXES:
            pair[axis+'_gap'] = mean(v[pair['generated']][axis] - v[pair['real']][axis]
                                    for v in votes.values())
    return dict(**group, naturalness_mean_gap=gap_sum/ntot, failed_metrics=fails,
                quantitative_G07_screen='FAIL' if fails else 'thresholds met, manual review pending',
                pairs=pairs)


def leakage(group):
    """Warning only. Do not discard or replace a sample after inspecting a cue."""
    features = np.array([x['features'] for x in group.values()])
    model = np.array([x['model'] for x in group.values()], dtype=bool)
    prior = np.array([x['prior_overlap_fraction'] for x in group.values()])
    counts = {}
    for expected, kind in ((True, 'generated'), (False, 'real')):
        chosen = model == expected
        counts[kind] = dict(selected=int(chosen.sum()), overlap_sites=int((prior[chosen] > 0).sum()),
                            overlap_fraction=float(np.mean(prior[chosen])),
                            mean_features=features[chosen].mean(0).tolist())
    legacy = (features[:, 0] < 1.) & (features[:, 1] > .154)
    optimist = []
    for vals in features.T:
        higher = vals[:, None] > vals[None, :]
        accuracy = (higher == model[:, None]).mean(0)
        optimist.append(float(max(accuracy.max(), 1.-accuracy.min())))
    return dict(groups=counts, prior_indicator_accuracy=float((legacy == model).mean()),
                posthoc_best_single_threshold_accuracy=optimist,
                warning='Post-hoc thresholds overfit a small paired sample. No screening by these values.')


def summarize(records, votes):
    by_scale, by_id = {}, {}
    for n, _ in LEVELS:
        subset = {k: v for k, v in records.items() if v['n'] == n}
        if not subset:
            by_scale[n*DX] = dict(quantitative_G07_screen='UNVERIFIED, no matched sites')
            continue
        stat = aggregate(subset, votes)
        stat['leakage_checks'] = leakage(subset)
        stat['by_reviewer'] = {k: aggregate(subset, {k: v}) for k, v in votes.items()}
        by_scale[n*DX] = stat
        for label, meta in subset.items():
            ratings = {k: v[label] for k, v in votes.items()}
            by_id[label] = {**meta, 'ratings': ratings,
                            'disagree_on_origin': len({r['call'] for r in ratings.values()}) > 1,
                            'spread': {a: max(v[a] for v in ratings.values()) -
                                           min(v[a] for v in ratings.values()) for a in AXES}}
    return dict(by_scale_m=by_scale, sites=by_id, complete_G07='UNVERIFIED',
                pending='Replay findings, retain dissent and adjudicate recurrent tells, '
                        'major defects and unresolved missing scales independently.')


def locate(rec, x, y):
    """Map normalized image coordinates to the center of the nearest displayed cell."""
    if not (0 <= x <= 100 and 0 <= y <= 100):
        raise ValueError('Supply x and y in [0,100] as percentages from the left and top.')
    n = rec['n']
    rr, cc = (min(n-1, int(v * n / 100)) for v in (y, x))
    for _ in range(rec['turns_ccw']):
        rr, cc = cc, n - 1 - rr
    if rec['mirror']:
        cc = n - 1 - cc
    r = rec['top_left_rc'][0] + rr
    c = rec['top_left_rc'][1] + cc
    return {'source': rec['source'], 'row_col': [r, c],
            'east_north_m': cell_center(rec['source'], r, c)}


def context(out, label, rec, fields):
    """Replay the anonymous crop and two full-field-shaded views around it."""
    grid = fields[rec['source']]
    patch = orient(grid, rec)
    if checksum(patch) != rec['surface_sha256']:
        raise ValueError(f'Replay differs for {label}')
    n = rec['n']
    side = min(384, n*3)
    top, left = rec['top_left_rc']
    r = min(max(0, top - n), len(grid) - side)
    c = min(max(0, left - n), len(grid) - side)
    img = Image.new('RGB', (990, 896), '#f2f5f6')
    pen = ImageDraw.Draw(img)
    pen.text((20, 14), f"{label}   /   {rec['source']}   /   {n*DX} m   /   60 m samples",
             '#24353c', font=font(22))
    pen.text((20, 50), 'As reviewed, two lights', '#324d59', font=font(17))
    pen.text((20, 316), f'North up   /   {side*DX} m   /   frame marks reviewed extent',
             '#324d59', font=font(17))
    for i, az in enumerate((315., 65.)):
        img.paste(azimuthal_shade(patch, az).resize((226, 226), Image.Resampling.BILINEAR),
                  (20 + i*250, 77))
        x0, y0 = 20 + i * 482, 346
        detail = azimuthal_shade(grid, az).crop((c, r, c+side, r+side))
        img.paste(detail.resize((460, 460), Image.Resampling.BILINEAR), (x0, y0))
        a, b = x0+(left-c)*460/side, y0+(top-r)*460/side
        pen.rectangle([a, b, a+n*460/side, b+n*460/side], outline='#d9471d', width=2)
    caption(pen, 20, 820, 945, NOTICE + ' Averaged, cropped, oriented and shaded.', 12)
    img.save(out/f'{label}.png')


def main():
    p = ArgumentParser()
    p.add_argument('--out', type=Path, default=SCRATCH, help='Packet directory')
    p.add_argument('--reviews', nargs='+', type=Path, required=True)
    p.add_argument('--replay', nargs='*', help='Replay all if empty, otherwise named IDs')
    p.add_argument('--locate', nargs=3, metavar=('ID', 'X_PERCENT', 'Y_PERCENT'))
    args = p.parse_args()
    sealed = freeze(args.out, args.reviews)
    records = json.loads((args.out/'key.json').read_text())['records']
    report = summarize(records, sealed)
    out = args.out / 'after-review'
    out.mkdir(exist_ok=True)
    save_json(out/'scores.json', report)
    for width, item in report['by_scale_m'].items():
        print(width, item['quantitative_G07_screen'], item.get('failed_metrics', []))
    if args.locate:
        label, x, y = args.locate
        print(label, locate(records[label], float(x), float(y)))
    if args.replay is not None:
        fields = load_fields()
        for label in args.replay or records:
            context(out, label, records[label], fields)


if __name__ == '__main__':
    main()
