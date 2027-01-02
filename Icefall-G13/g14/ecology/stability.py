"""Inspect threshold, adjacency and location sensitivity without selecting winners."""
import argparse
import json
import os
from pathlib import Path

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from scipy import ndimage as nd
from observer import gentle, patch


def blocks(grid, dr, dc):
    x = grid[3+dr:1149+dr, 3+dc:1149+dc]
    return x.reshape(382, 3, 382, 3).mean((1, 3))


def area(mask, diagonal):
    labels = nd.label(mask, np.ones((3, 3), bool) if diagonal else None)[0]
    return float(np.bincount(labels.ravel())[1:].max(initial=0) * .0036)


def audit(fields, z, standing, sea):
    reference = {key: [] for key in fields}
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            low = gentle(*(blocks(a, dr, dc) for a in (z, standing, sea)), 60.)
            for key, grass in fields.items():
                x = blocks(grass, dr, dc)
                mask = low & (x >= .5)
                core = nd.binary_erosion(mask, structure=np.ones((3, 3), bool))
                strong = low & (x >= .6)
                reference[key].append(dict(E_m=dc*20, N_m=-dr*20, eligible_km2=float(low.sum()*.0036),
                                           majority_km2=float(mask.sum()*.0036),
                                           largest8_km2=area(mask, True),
                                           largest4_km2=area(mask, False),
                                           largest4_core_km2=area(core, False),
                                           strong_largest8_km2=area(strong, True)))
    return reference


def patch_window(mask):
    """Pick the most interior point of the largest 8-connected patch."""
    values = patch(mask)
    if not values['patches']:
        return None
    east, north = (values['interior_point_E_m'], values['interior_point_N_m'])
    row = int(round((11520 - north)/20. - .5))
    col = int(round((11520 + east)/20. - .5))
    r, c = np.clip([row, col], 60, 1091)
    return slice(r-60, r+61), slice(c-60, c+61)


def render(folder, seed, fields, wet, z, standing, sea, mask):
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    bounds = patch_window(mask)
    if bounds is None:
        return
    row, col = bounds
    extent = (col.start*.02 - 11.52, col.stop*.02 - 11.52,
              11.52 - row.stop*.02, 11.52 - row.start*.02)
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.5), facecolor='#fcfaf6')
    ink = '#163342'
    note = '#42565e'
    fig.subplots_adjust(left=.05, right=.97, top=.807, bottom=.158, wspace=.14)
    fig.text(.045, .925, 'Inside the largest predicted opening', fontsize=21,
             color=ink, weight='bold')
    fig.text(.045, .867, f'Icefall   /   {seed}     •     E2 aquifer on G13 terrain, no wind     '
             '•     2.42 km view, north up, axes in km', color=note, fontsize=12)
    low = gentle(z, standing, sea, 20.)
    land = ~(sea | (standing >= .05))
    g = fields['hydro']
    labels = np.where(land, np.where(low, 2 + (g >= .5), 1), 0)
    age = [(axes[0], 'Water table depth   ·   m', wet, 'BrBG_r', 0., .84),
           (axes[1], 'Grass fraction   ·   20 m', g, 'YlGn_r', 0., 1.)]
    for ax, label, layer, cmap, floor, ceiling in age:
        style = plt.get_cmap(cmap).copy()
        style.set_bad(ink)
        a = ax.imshow(np.ma.masked_array(layer[bounds], ~land[bounds]), extent=extent,
                      vmin=floor, vmax=ceiling, cmap=style, interpolation='nearest')
        ax.set_title(label, loc='left', color=ink, fontsize=12, pad=8, weight='bold')
        cax = ax.inset_axes([.05, -.09, .90, .027])
        cb = fig.colorbar(a, cax=cax, orientation='horizontal')
        if layer is g:
            cb.set_ticks([0., .5, 1.], labels=['0%', '50%', '100%'])
        else:
            cb.set_ticks([0., .14, .42, .84], labels=['0', '0.14', '0.42', '≥0.84'])
        cb.ax.tick_params(length=0, pad=1, labelsize=8)
        cb.outline.set_visible(False)
    ax = axes[2]
    ax.set_title('Majority grass   ·   20 m vs 60 m', loc='left', fontsize=12,
                 color=ink, weight='bold', pad=8)
    ax.imshow(labels[bounds], interpolation='nearest', extent=extent,
              cmap=ListedColormap([ink, '#85786d', '#576d47', '#ffe66f']), vmin=0, vmax=3)
    boundary = mask.repeat(3, 0).repeat(3, 1)[bounds][::-1]
    ax.contour(np.linspace(extent[0]+.01, extent[1]-.01, 121),
               np.linspace(extent[2]+.01, extent[3]-.01, 121), boundary.astype(float),
               levels=[.5], colors='white', linewidths=.9)
    ax.text(.5, -.086, 'Yellow    20 m majority     /     White outline    60 m majority',
            ha='center', va='center', transform=ax.transAxes, color=ink, fontsize=9)
    for ax in axes:
        ax.set_frame_on(False)
        ax.tick_params(length=0, pad=3, labelsize=8, colors=note)
    fig.text(.045, .034, 'The most interior cell of the largest 60 m patch defines this crop.  '
             'Navy marks water.  The right map shows ineligible land in brown and other gentle ground in green.',
             color=note, fontsize=10)
    fig.savefig(folder / f'{seed}-interior.png', dpi=140)
    plt.close(fig)


def run(folder, seed):
    with np.load(folder / f'{seed}-cover.npz', allow_pickle=False) as z:
        inputs = z['z'], z['standing'], z['sea']
        low = z['eligible60']
        fields = dict(g13=z['g13'], wind=z['grass'])
    with np.load(folder / f'{seed}-water.npz', allow_pickle=False) as z:
        fields['hydro'] = z['hydro_only']
        wet = z['depth']
    with np.load(folder / f'{seed}-joint.npz', allow_pickle=False) as z:
        fields['joint'] = z['grass']
    results = audit(fields, *inputs)
    (folder / f'{seed}-phase.json').write_text(json.dumps(results, indent=2, allow_nan=False)+'\n')
    for key, tests in results.items():
        print(seed, key, {col: (min(m[col] for m in tests), max(m[col] for m in tests))
                          for col in tests[0] if col.endswith('km2')})
    mask = low & (fields['hydro'].reshape(384, 3, 384, 3).mean((1, 3)) >= .5)
    if patch(mask) != json.loads((folder / f'{seed}-E2.json').read_text())['changes']['central']['no_wind']['grass60']:
        raise ValueError('Saved map and native audit disagree')
    render(folder, seed, fields, wet, *inputs, mask)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    folder = p.parse_args().out
    os.environ['MPLCONFIGDIR'] = str(folder / 'matplotlib')
    os.environ['MPLBACKEND'] = 'Agg'
    for seed in (281115, 321492):
        run(folder, seed)
