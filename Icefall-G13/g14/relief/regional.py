"""Open-label regional maps and post-hoc relief matching. Keep outside blind/."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from directional import BINS, HALF_SPANS, chords, positions, ratio, write_csv
from fields import (CONTROL, DX, NOTICE, SCRATCH, SEEDS, azimuthal_shade,
                    caption, font, load_fields)


def catalog(z):
    rc, unit, angle = positions(z)
    local_range = ndi.maximum_filter(z, 33) - ndi.minimum_filter(z, 33)
    labels = np.stack([angle // 5, local_range[tuple(rc)] // 100, z[tuple(rc)] // 250], axis=1)
    return angle, labels.astype(np.int64), chords(z, rc, unit)


def strata(model, control, lo, hi, levels, minimum=30):
    members = []
    features = []
    for angle, labels, _ in (model, control):
        mask = (angle >= lo) & (angle < hi)
        members.append(np.flatnonzero(mask))
        features.append(labels[mask, :levels])
    _, indices = np.unique(np.vstack(features), axis=0, return_inverse=True)
    ma, ca = np.split(indices.ravel(), [len(members[0])])
    n = int(indices.max(initial=-1) + 1)
    mc, cc = np.bincount(ma, minlength=n), np.bincount(ca, minlength=n)
    common = (mc >= minimum) & (cc >= minimum)
    model_idx = members[0][common[ma]]
    control_idx = members[1][common[ca]]
    ref_weight = mc[ca[common[ca]]] / cc[ca[common[ca]]]
    if not np.isclose(ref_weight.sum(), len(model_idx), rtol=1e-12):
        raise ValueError('Weight imbalance')
    status = dict(strata=int(common.sum()), model_total=len(ma), reference_total=len(ca),
                  model_matched=len(model_idx), reference_matched=len(control_idx),
                  model_fraction=ratio(len(model_idx), len(ma)),
                  reference_fraction=ratio(len(control_idx), len(ca)))
    return status, model_idx, control_idx, ref_weight


def wmedian(a, weights):
    idx = np.argsort(a)
    mass = np.cumsum(weights[idx])
    return float(a[idx[np.searchsorted(mass, mass[-1]*.5 - 1.e-9)]])


def adjusted(model, control, name, ref):
    for lo, hi in BINS:
        for dim in (2, 3):
            status, i, j, weights = strata(model, control, lo, hi, dim)
            lower_half = min(len(i), len(j)) < 500
            row = dict(model=name, reference=ref, band=f'{lo}-{hi}', altitude=dim == 3,
                       **status, supported=not lower_half and status['model_fraction'] >= .5)
            if not lower_half:
                for h in HALF_SPANS:
                    mt, ml = [wmedian(abs(x[i]), np.ones(len(i))) for x in model[2][h]]
                    ct, cl = [wmedian(abs(x[j]), weights) for x in control[2][h]]
                    row.update({f'T_model_m_{h}': mt, f'T_reference_m_{h}': ct,
                                f'L_model_m_{h}': ml, f'L_reference_m_{h}': cl,
                                f'T_ratio_{h}': ratio(mt, ct), f'L_ratio_{h}': ratio(ml, cl),
                                f'T_over_L_ratio_{h}': ratio(ratio(mt, ml), ratio(ct, cl))})
            yield row


def broad_plate(fields, az, out):
    side, pad, header, rowstep = 499, 26, 149, 580
    width = (side+pad)*3 + pad
    height = header + rowstep*2 + 132
    img = Image.new('RGB', (width, height), '#f4f5f3')
    draw = ImageDraw.Draw(img)
    draw.text((pad, 20), 'Shaded relief   /   19.98 km windows', '#102c3a', font=font(35))
    draw.text((pad, 79), 'Unmatched geographic context     •     60 m cells     •     North up'
              f'     •     Light {az}° at 40° elevation     •     1× relief',
              '#395971', font=font(21))
    draw.line((pad, 127, width-pad, 127), '#b5c6cc')
    records = []
    for i, key in enumerate(SEEDS + ('Haast',) + CONTROL[:3]):
        z = fields[key][25:358, 25:358]
        frac = float((z > 0).mean())
        records.append(dict(source=key, side_m=333*DX, positive_fraction=frac))
        x = pad + (i % 3)*(side+pad)
        y = header + (i // 3)*rowstep
        label = f'G13   /   {key}' if key in SEEDS else f'NZ   /   {key}'
        draw.text((x, y), label, '#10334a', font=font(23))
        draw.text((x+side, y+3), f'{frac:.1%} above zero', '#405f70', font=font(17), anchor='ra')
        img.paste(azimuthal_shade(z, az).resize((side, side), Image.Resampling.BILINEAR), (x, y+40))
        x2 = x + round(5000/19980*side)
        draw.line((x, y+554, x2, y+554), '#122e44', width=3)
        draw.text((x2+11, y+544), '5 km', '#23445a', font=font(16))
    y = header + rowstep*2 + 12
    draw.line((pad, y, width-pad, y), '#b5c6cc')
    end = caption(draw, pad, y+12, width-2*pad, NOTICE +
                  ' Reprojected, averaged, cropped and shaded. Navy denotes elevations'
                  ' at or below zero. These mainland windows truncate catchments.', 15)
    img.crop((0, 0, width, end+24)).save(out/f'region-{az}.png')
    return records


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--out', type=Path, default=SCRATCH/'regional')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    group = load_fields()
    records = [broad_plate(group, az, args.out) for az in (315, 65)]
    write_csv(args.out/'context.csv', records[0])
    indexed = {k: catalog(z) for k, z in group.items()}
    results = [row for s in SEEDS for r in CONTROL
               for row in adjusted(indexed[s], indexed[r], s, r)]
    write_csv(args.out/'conditioned.csv', results)
    print(len(results), 'comparisons,', sum(r['supported'] for r in results), 'with support')
