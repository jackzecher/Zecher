"""Draw a compact 60 m E2 report directly from the central simulation fields."""
from io import BytesIO
from pathlib import Path
import argparse
import json
import os
for key in ('OPENBLAS_NUM_THREADS', 'NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy.ndimage import label


def blocks(x):
    return x.reshape(384, 3, 384, 3).mean((1, 3))


def figure(folder, dest, seed):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap
    from matplotlib.patches import Rectangle

    report = json.loads((folder / f'{seed}-E2.json').read_text())
    with np.load(folder / f'{seed}-cover.npz', allow_pickle=False) as a:
        low = a['eligible60']
        old = blocks(a['g13'])
        water = (blocks(a['sea']) > .5) | (blocks(a['standing']) >= .05)
    with np.load(folder / f'{seed}-water.npz', allow_pickle=False) as a:
        new = blocks(a['hydro_only'])
    case = report['changes']['central']['no_wind']
    results = case['grass60']
    reference = report['g13']['grass']['grass60']
    mask = low & (new >= .5)
    labels, count = label(mask, np.ones((3, 3), bool))
    if count == 0:
        raise ValueError('No candidate patch to inspect')
    largest = labels == (np.argmax(np.bincount(labels.ravel())[1:])+1)
    np.testing.assert_allclose([largest.sum()*.0036, mask.sum()*.0036,
                                (low & (old >= .5)).sum()*.0036],
                               [results['largest_km2'], results['km2'], reference['km2']], atol=1.e-10)
    # One hundred blocks on each side. Four pixels per block in the final image.
    i = int(round(191.5 - results['interior_point_N_m'] / 60))
    j = int(round(191.5 + results['interior_point_E_m'] / 60))
    if not largest[i, j]:
        raise ValueError('Patch centre mismatch')
    r, c = np.clip([i-50, j-50], 0, 284)
    bounds = slice(r, r + 100), slice(c, c + 100)
    left = (c-192)*.06
    top = (192-r)*.06
    ink, muted, ocean, rock = '#112f38', '#436069', '#102d42', '#b8bdbc'
    ground = '#234e44'
    gold = '#ffbf3f'
    red = '#ed663c'
    palette = LinearSegmentedColormap.from_list(
        'grass', [ground, '#5c825d', '#95ac63', '#d2cd73', '#f8df86', '#f5f2ca'])
    palette.set_bad(ocean)
    color = np.where(water, 0, np.where(~low, 1, np.where(~mask, 2, np.where(largest, 4, 3))))
    width, height = 1400, 754
    fig = plt.figure(figsize=(width/100, height/100), dpi=100, facecolor='#f8f7f2')

    def line(x, y, msg, size=11, bold=False, shade=ink, **fmt):
        fig.text(x/width, 1-y/height, msg, ha='left', va='top', fontsize=size, color=shade,
                 fontweight='bold' if bold else 'normal', **fmt)

    def axes(x, y, w, h):
        return fig.add_axes([x/width, 1.-(y+h)/height, w/width, h/height])

    line(42, 21, 'Groundwater flow and predicted grass cover', 22, True)
    line(1080, 28, f'ICEFALL   /   E2   /   {seed}', 12, True, muted)
    line(42, 68, '6 km square around the largest E2 opening     •     60 m cells     •     North up'
         f'     •     Northwest corner  E {left:.2f} km,  N {top:.2f} km', 12, shade=muted)
    for index, (x, title) in enumerate([(42, 'G13   /   Single drainage path'),
                                        (500, 'E2   /   Flow across mesh faces'),
                                        (958, 'E2   /   Connected lowland grass')]):
        line(x, 112, title, 13, True)
        ax = axes(x, 144, 400, 400)
        ax.set_axis_off()
        if index < 2:
            data = [old, new][index]
            m = ax.imshow(np.ma.masked_array(data[bounds], water[bounds]), interpolation='nearest',
                          cmap=palette, vmin=0., vmax=.60)
            cb = fig.colorbar(m, cax=axes(x+7, 561, 382, 12), orientation='horizontal')
            cb.set_ticks([0, .15, .30, .45, .60], labels=['0%', '15%', '30%', '45%', '≥60%'])
            cb.ax.tick_params(labelsize=9, length=0, pad=4, colors=muted)
            cb.outline.set_visible(False)
        else:
            ax.imshow(color[bounds], interpolation='nearest',
                      cmap=ListedColormap([ocean, rock, ground, gold, red]), vmin=0, vmax=4)
            for a, b, fill, caption in [(x, 560, red, 'Largest patch'),
                                       (x+185, 560, gold, 'Other majority cells'),
                                       (x, 584, ground, 'Other eligible'),
                                       (x+185, 584, rock, 'Excluded ground')]:
                fig.add_artist(Rectangle((a/width, 1-(b+13)/height), 15/width, 13/height,
                                         facecolor=fill, edgecolor='none', transform=fig.transFigure))
                line(a+21, b-2, caption, 10, shade=muted)
    fig.add_artist(Rectangle((42/width, 1-625/height), 1316/width, 1/height,
                             facecolor='#bac9c7', edgecolor='none', transform=fig.transFigure))
    line(42, 641, f"23.04 km square   /   G13 majority  {reference['km2']:.4f} km²      "
         f"E2 majority  {results['km2']:.4f} km²     Largest patch  {results['largest_km2']:.4f} km²"
         f"  (four neighbours  {results['largest_four_neighbor_km2']:.4f} km²)", 12, True)
    line(42, 678, 'Both cover panels show all elevations. The patch test requires at least 50% grass, '
         'slope below 8°, ground between 0 and 200 m, and under 5 cm of water.', 11, shade=muted)
    line(42, 705, 'Navy marks water. The same vegetation equations run on both surfaces with no wind treatment. '
         'These are potential habitats on development states.', 11, shade=muted)
    for quality in (90, 87, 84, 81, 78, 75, 72, 69, 66, 63, 60, 57, 54, 51):
        jpeg = BytesIO()
        fig.savefig(jpeg, dpi=100, format='jpg', pil_kwargs=dict(optimize=True, quality=quality, subsampling=2))
        if len(jpeg.getvalue()) < 140000:
            break
    else:
        raise ValueError('Figure too large for review')
    plt.close(fig)
    path = dest / f'{seed}-aquifer.jpg'
    path.write_bytes(jpeg.getvalue())
    print(path, path.stat().st_size, 'bytes', 'JPEG quality', quality)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    p.add_argument('--dest', type=Path)
    args = p.parse_args()
    target = args.dest or args.out
    target.mkdir(exist_ok=True, parents=True)
    os.environ['MPLCONFIGDIR'] = str(args.out / 'matplotlib')
    os.environ['MPLBACKEND'] = 'Agg'
    for development_seed in (281115, 321492):
        figure(args.out, target, development_seed)
