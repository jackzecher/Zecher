"""Terrain-only diagnostics frozen in PROTOCOL.md. No channel or erosion labels."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import resource
from statistics import median
import time

import numpy as np
from scipy import ndimage as ndi

from fields import CONTROL, DX, HERE, INPUTS, MOUNTAINS, SCRATCH, SEEDS, digest, load_fields, save_json

BINS = ((8, 20), (20, 35), (35, 50), (50, 70))
HALF_SPANS = (120, 300)
VIEWS = ('native', 'smooth', 'blocks', 'axial', 'diagonal')
METRICS = tuple(f'{label}_{h}' for h in HALF_SPANS
                for label in ('T_m', 'L_m', 'T_over_L', 'T_positive_p90_m', 'T_negative_p10_m')) + (
                    'T_short_over_long', 'L_short_over_long')


def ratio(a, b):
    return a / b if a is not None and b is not None and b != 0 else None


def positions(z):
    smooth = ndi.gaussian_filter(z.astype(float), 120 / DX, radius=6)
    dr, dc = np.gradient(smooth, DX)
    tangent = np.hypot(dr, dc)
    slope = np.rad2deg(np.arctan(tangent))
    keep = ndi.minimum_filter(z, size=15, mode='constant', cval=0.) > 60.
    keep[:16, :] = keep[-16:, :] = keep[:, :16] = keep[:, -16:] = False
    r, c = np.nonzero(keep & (slope >= BINS[0][0]) & (slope < BINS[-1][1]))
    unit = np.array([dr[r, c], dc[r, c]]) / tangent[r, c]
    return np.array([r, c]), unit, slope[r, c]


def sag(z, rc, unit, half_span):
    """Height of the mean of two opposite endpoints above the chord center."""
    d = unit * (half_span / DX)
    def sample(p):
        return ndi.map_coordinates(z, p, order=1, prefilter=False, mode='constant', cval=np.nan)
    v = .5 * (sample(rc + d) + sample(rc - d)) - z[tuple(rc)]
    if not np.isfinite(v).all():
        raise ValueError('Chord left valid elevation support')
    return v


def chords(z, rc, unit):
    tangent = np.array([-unit[1], unit[0]])
    return {h: (sag(z, rc, tangent, h), sag(z, rc, unit, h)) for h in HALF_SPANS}


def summarize(values, indices):
    metrics = {}
    for h in HALF_SPANS:
        across, along = values[h]
        t = across[indices]
        a = float(np.median(np.abs(t)))
        b = float(np.median(np.abs(along[indices])))
        lo, hi = np.percentile(t, [10., 90.])
        metrics.update({f'T_m_{h}': a, f'L_m_{h}': b, f'T_over_L_{h}': ratio(a, b),
                        f'T_positive_p90_m_{h}': float(hi), f'T_negative_p10_m_{h}': float(-lo)})
    for key in ('T', 'L'):
        metrics[key + '_short_over_long'] = ratio(metrics[key+'_m_120'], metrics[key+'_m_300'])
    return metrics


def summarize_blocks(values, idx, tile):
    # Centers are in nonoverlapping tiles. Their stencils can cross a block edge.
    selected = tile[idx]
    blocks, counts = np.unique(selected, return_counts=True)
    measures = [summarize(values, idx[selected == b]) for b in blocks[counts >= 64]]
    out = {'n_blocks': len(measures), 'n_block_cells': int(sum(counts[counts >= 64]))}
    if len(measures) >= 5 and len(idx) >= 500:
        for metric in METRICS:
            good = [x[metric] for x in measures if x[metric] is not None]
            out[metric] = median(good) if len(good) >= 5 else None
    return out


def field_stats(z, name):
    rc, unit, slope = positions(z)
    axial = np.abs(unit).max(axis=0) >= np.cos(np.deg2rad(22.5))
    tile = (rc[0] // 32) * ((z.shape[1] + 31) // 32) + rc[1] // 32
    native = chords(z, rc, unit)
    smooth = chords(ndi.gaussian_filter(z, 1., radius=3), rc, unit)
    for lo, hi in BINS:
        base = (slope >= lo) & (slope < hi)
        for mode in VIEWS:
            mask = base.copy()
            if mode in ('axial', 'diagonal'):
                mask &= axial if mode == 'axial' else ~axial
            idx = np.flatnonzero(mask)
            row = dict(field=name, band_deg=f'{lo}-{hi}', view=mode, n=len(idx))
            if mode == 'blocks':
                row.update(summarize_blocks(native, idx, tile))
            elif len(idx) >= 500:
                row.update(summarize(smooth if mode == 'smooth' else native, idx))
            yield row


def compare(rows):
    lookup = {(r['field'], r['band_deg'], r['view']): r for r in rows}
    for source in SEEDS:
        for lo, hi in BINS:
            band = f'{lo}-{hi}'
            for mode in VIEWS + ('controls_smoothed_only',):
                view = 'native' if mode == 'controls_smoothed_only' else mode
                ref_view = 'smooth' if mode == 'controls_smoothed_only' else mode
                sample = lookup[source, band, view]
                controls = [lookup[k, band, ref_view] for k in MOUNTAINS]
                row = dict(field=source, band_deg=band, view=mode, n=sample['n'],
                           n_references=sum(c.get('T_m_120') is not None for c in controls))
                for k in METRICS:
                    observed = [c[k] for c in controls if c.get(k) is not None]
                    benchmark = median(observed) if len(observed) >= 2 else None
                    row[k] = ratio(sample.get(k), benchmark)
                yield row


def write_csv(path, rows):
    names = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=names, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = ArgumentParser()
    p.add_argument('--out', type=Path, default=SCRATCH/'directional')
    args = p.parse_args()
    t = time.perf_counter()
    args.out.mkdir(parents=True, exist_ok=True)
    fields = load_fields()
    measurements = [row for name in CONTROL + SEEDS for row in field_stats(fields[name], name)]
    write_csv(args.out / 'fields.csv', measurements)
    write_csv(args.out / 'ratios.csv', list(compare(measurements)))
    report = {'protocol_sha256': digest(HERE/'PROTOCOL.md'), 'input_archives': INPUTS,
              'seconds': round(time.perf_counter()-t, 2),
              'process_peak_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              'files_sha256': {name: digest(args.out/name) for name in ['fields.csv', 'ratios.csv']}}
    save_json(args.out/'run.json', report)
    print(len(measurements), 'field-band-view rows', report['seconds'], 'seconds',
          report['process_peak_kib'], 'peak KiB')


if __name__ == '__main__':
    main()
