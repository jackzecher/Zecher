"""Post-hoc cross profiles. Use every original B1 section and verify its measurements."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from directional import write_csv
from fields import (CONTROL, DX, NOTICE, ROOT, SCRATCH, SEEDS, azimuthal_shade,
                    caption, digest, font, load_fields)

sys.path.insert(0, str(ROOT/'validation'))
from reference.benchmark.evaluate import d8

HASHES = {
    'controls': '064cf543bb6f7608b1568dc82c7626c06157fbb523fccab01cbaad57c9991f46',
    '281115': 'd7f56e65b7cb1117057216e97ec8f4fa2d3866a967bec836b6a741a284bd0faa',
    '321492': '9f39d62f54630c4cef6205ba74296f64f7e4eee8a33c95685d48164ff398b8c6',
}
RADII = (120, 240, 360, 720)


def original(name):
    if name in SEEDS:
        path = ROOT / f'evidence/validation/{name}-profiles.npz'
        key, column = name, 'sections'
    else:
        path = ROOT / 'validation/reference/benchmark/controls_profiles.npz'
        key, column = 'controls', name+'_sections'
    if digest(path) != HASHES[key]:
        raise ValueError(f'Section input differs for {name}')
    with np.load(path, allow_pickle=False) as data:
        return data[column].copy()


def sources(receivers, areas):
    """Dominant upstream by largest drained area, tie to smaller flat index."""
    donor = np.full(receivers.size, -1, dtype=np.int64)
    i = np.flatnonzero(receivers >= 0)
    # Within each receiver group, decreasing area then increasing index.
    src = i[np.lexsort((i, -areas[i], receivers[i]))]
    unique, first = np.unique(receivers[src], return_index=True)
    donor[unique] = src[first]
    return donor


def follow(shape, height, edges, i, metres):
    """Interpolate exactly at the requested D8 path distance."""
    row, col = divmod(i, shape[1])
    while metres > 0:
        j = edges[i]
        if j < 0:
            raise ValueError('D8 trace left the saved section')
        r2, c2 = divmod(j, shape[1])
        step = DX * np.hypot(r2-row, c2-col)
        if step == 0:
            raise ValueError('D8 self-loop')
        if step >= metres:
            t = metres / step
            return np.array([row+t*(r2-row), col+t*(c2-col),
                             height[i]+t*(height[j]-height[i])])
        i, row, col = j, r2, c2
        metres -= step
    return np.array([row, col, height[i]])


def profiles(z, sections):
    rec, area, _ = d8(z, DX)
    rec, area = rec.ravel(), area.ravel()
    upstream = sources(rec, area)
    flat = z.ravel()
    rc = sections[:, :2].astype(int)
    centers = np.ravel_multi_index(rc.T, z.shape)
    normal = []
    long_sag = []
    for i in centers:
        up = follow(z.shape, flat, upstream, i, 180.)
        j = i
        for _ in range(3):
            j = rec[j]
            if j < 0:
                raise ValueError('Section has no downstream support')
        dr, dc = np.array(divmod(j, z.shape[1])) - up[:2]
        normal.append(np.array([-dc, dr]) / np.hypot(dr, dc))
        left = follow(z.shape, flat, upstream, i, 120.)[2]
        right = follow(z.shape, flat, rec, i, 120.)[2]
        long_sag.append(abs((left+right)/2 - flat[i]))
    normal = np.asarray(normal)
    offsets = np.arange(-24, 25) * .5
    coords = rc.T[:, :, None] + normal.T[:, :, None] * offsets
    across = ndi.map_coordinates(z, coords, order=1, mode='nearest', prefilter=False)
    relative = across - flat[centers, None]
    check = np.column_stack([rc, flat[centers], area[centers], relative[:, -1], relative[:, 0],
                             relative[:, 25:].max(1), relative[:, :24].max(1)])
    error = float(np.max(abs(sections - check)))
    if error > 1e-7:
        raise ValueError(f'Reconstructed B1 section mismatch ({error})')
    paired = (relative[:, 23::-1] + relative[:, 25:]) / 2
    measures = {f'rise_{h}_m': paired[:, h // 30 - 1] for h in RADII}
    measures['absolute_sag_along_D8_120_m'] = np.asarray(long_sag)
    valid = (across.min(1) > 0.) & (relative[:, -1] >= 60.) & (relative[:, 0] >= 60.)
    for h in RADII[:-1]:
        measures[f'relative_rise_{h}'] = np.divide(
            measures[f'rise_{h}_m'], paired[:, -1],
            out=np.full(len(rc), np.nan), where=valid)
    return rc, normal, relative, measures, valid, error


def separated(rc, ids):
    out = []
    for i in np.random.default_rng(36411).permutation(ids):
        if len(out) and np.any(((rc[out]-rc[i])**2).sum(1) < (1440/DX)**2):
            continue
        out.append(i)
    return np.asarray(out, dtype=int)


def collect(name, z):
    saved = original(name)
    rc, normal, relative, values, valid, error = profiles(z, saved)
    result = []
    example = None
    for cutoff in (60, 400):
        ok = saved[:, 2] > cutoff
        ids = np.flatnonzero(ok & valid)
        groups = {'all': np.flatnonzero(ok), 'two_sides': ids,
                  'thinned_two_sides': separated(rc, ids)}
        for group, chosen in groups.items():
            row = dict(source=name, cutoff_m=cutoff, group=group, n=len(chosen),
                       b1_max_abs_error=error)
            if len(chosen) >= 10:
                for key, arr in values.items():
                    if not (group == 'all' and key.startswith('relative_')):
                        row[key] = float(np.median(arr[chosen]))
                if cutoff == 60 and group == 'two_sides':
                    i = ids[np.argmin(abs(values['relative_rise_240'][ids] - row['relative_rise_240']))]
                    example = (rc[i], normal[i], relative[i])
                    row.update(example_row=int(rc[i, 0]), example_col=int(rc[i, 1]),
                               example_area_km2=float(saved[i, 3]),
                               example_relative_240=float(values['relative_rise_240'][i]))
            result.append(row)
    return result, example


def valley_sheet(out, fields, examples):
    width, pad, col, top, step = 1544, 24, 503, 122, 516
    img = Image.new('RGB', (width, top+step*2+140), '#f4f5f4')
    draw = ImageDraw.Draw(img)
    draw.text((pad, 16), 'Cross-valley relief   /   1.50 km views', '#102c3a', font=font(31))
    draw.text((pad, 67), 'Open-label examples near each group’s median normalized rise at 240 m'
              '     •     60 m spacing     •     North up     •     Two lights per site',
              '#385669', font=font(18))
    for i, key in enumerate(SEEDS + ('Haast',) + CONTROL[:3]):
        x, y = pad + col*(i % 3), top + step*(i // 3)
        title = ('G13  /  ' if key in SEEDS else 'NZ  /  ') + key
        draw.text((x, y), title, '#122b3b', font=font(21))
        if examples[key] is None:
            draw.text((x, y+65), 'Fewer than ten sections', '#444444', font=font(18))
            continue
        (r, c), normal, relative = examples[key]
        draw.text((x+232, y+3), f'row {r}, col {c}', '#3d606e', font=font(16))
        field = fields[key]
        side = 225
        for j, az in enumerate((315., 65.)):
            shade = azimuthal_shade(field, az)
            # White blank outside actual field extent. Never pad with invented relief.
            canvas = Image.new('RGB', (25, 25), '#ffffff')
            a, b = max(c-12, 0), max(r-12, 0)
            crop = shade.crop((a, b, min(c+13, field.shape[1]), min(r+13, field.shape[0])))
            canvas.paste(crop, (a-c+12, b-r+12))
            ox, oy = x+j*(side+10), y+36
            img.paste(canvas.resize((side, side), Image.Resampling.BILINEAR), (ox, oy))
            ox, oy = ox + side/2, oy + side/2
            if j == 1:
                # Positive offset projects to the right of the section plot.
                dr, dc = normal * 12 * side/25.
                draw.line((ox-dc, oy-dr, ox+dc, oy+dr), '#fb8a2d', width=2)
                draw.ellipse((ox+dc-5, oy+dr-5, ox+dc+5, oy+dr+5), fill='#fb8a2d')
                draw.ellipse((ox-3, oy-3, ox+3, oy+3), fill='#173e53')
        xp, yp = x+22, y+450
        for height in (0, 300, 600):
            sy = yp - height*.25
            draw.line((xp, sy, xp+360, sy), '#b7c9d1', width=1)
            draw.text((xp+370, sy-9), f'{height} m', '#456171', font=font(14))
        curve = [(xp+k*7.5, yp-h*.25) for k, h in enumerate(relative)]
        if min(pt[1] for pt in curve) < y+265 or max(pt[1] for pt in curve) > y+479:
            raise ValueError('Extend plot to contain measured relief')
        draw.line(curve, '#123d53', width=3)
        ex, ey = curve[-1]
        draw.ellipse((ex-5, ey-5, ex+5, ey+5), fill='#fb8a2d')
        for k, text in [(0, '−720 m'), (180, '0'), (360, '+720 m')]:
            draw.text((xp+k, yp+20), text, '#3e5868', font=font(14), anchor='ma')
    y = top + step*2
    draw.text((pad, y), 'Profile   /   1× elevation, relative to traced low point. Orange dot marks'
              ' positive section end. D8 catchments 1–5 km². No flow or water depth inferred.',
              '#153c52', font=font(16))
    end = caption(draw, pad, y+40, width-2*pad, NOTICE +
                  ' Reprojected, averaged, cropped, sampled and shaded.', 14)
    img.crop((0, 0, width, end+18)).save(out/'examples.png')


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--out', type=Path, default=SCRATCH/'valleys')
    folder = p.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    data = load_fields()
    per_field = {k: collect(k, data[k]) for k in SEEDS+CONTROL}
    write_csv(folder/'sections.csv', [r for result, _ in per_field.values() for r in result])
    valley_sheet(folder, data, {k: panel for k, (_, panel) in per_field.items()})
