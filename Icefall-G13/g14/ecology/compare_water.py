"""E2 matched windows. Render computed fields with fixed colour scales."""
import os
from pathlib import Path
import json
import argparse

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np

from render import window


def compare(folder, seed):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    with np.load(folder / f'{seed}-cover.npz', allow_pickle=False) as z:
        lo = z['eligible60']
        row, col = window(z['eligible'])
        sea = z['sea'] | (z['standing'] >= .05)
        g13 = z['g13']
        olddepth = z['water_table']
        storm = z['grass']
    with np.load(folder / f'{seed}-water.npz', allow_pickle=False) as z:
        newdepth = z['depth']
        aquifer = z['hydro_only']
    with np.load(folder / f'{seed}-joint.npz', allow_pickle=False) as z:
        joint = z['grass']
    stats = json.loads((folder / f'{seed}-E2.json').read_text())
    case = stats['changes']['central']
    names = ['G13', 'Wind only', 'Aquifer only', 'Wind + aquifer']
    extent = (col.start*.02 - 11.52, col.stop*.02 - 11.52,
              11.52 - row.stop*.02, 11.52 - row.start*.02)
    bounds = row, col
    ink = '#163342'
    note = '#40595f'
    wet = plt.get_cmap('BrBG_r').copy()
    wet.set_bad(ink)
    blend = LinearSegmentedColormap.from_list(
        'meadow', ['#1d523c', '#809f58', '#f8dd74', '#e39838', '#c84522'])
    blend.set_bad(ink)
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 12), facecolor='#fcfaf6')
    fig.subplots_adjust(left=.045, bottom=.138, top=.875, right=.977, hspace=.235, wspace=.12)
    fig.text(.045, .952, 'How drainage changes habitat', fontsize=23, color=ink, weight='bold')
    fig.text(.045, .916, f'Icefall   /   {seed}     •     The same 4.02 km lowland window at 20 m '
             'spacing     •     North up, axes in km     •     Water in navy', color=note, fontsize=12)
    for ax in axes.ravel():
        ax.set_frame_on(False)
        ax.tick_params(length=0, labelsize=8, pad=4, colors=note)
    for ax, data, label in zip(axes[:, 0], [olddepth, newdepth], ['G13 depth', 'Aquifer depth']):
        ax.set_title(label+'   ·   m below ground', loc='left', fontsize=12, color=ink, weight='bold', pad=8)
        artist = ax.imshow(np.ma.masked_array(data[bounds], sea[bounds]), extent=extent, vmin=0, vmax=.84,
                           interpolation='nearest', cmap=wet)
        cax = ax.inset_axes([.05, -.079, .90, .022])
        cb = fig.colorbar(artist, cax=cax, orientation='horizontal')
        cb.set_ticks([0., .14, .42, .84], labels=['0', '0.14', '0.42', '≥0.84'])
        cb.ax.tick_params(length=0, labelsize=8, pad=1)
        cb.outline.set_visible(False)
    for ax, data, label in zip(axes[:, 1:].ravel(), [g13, storm, aquifer, joint], names):
        ax.set_title(label + '   ·   grass fraction', loc='left', color=ink, fontsize=12, weight='bold', pad=8)
        artist = ax.imshow(np.ma.masked_array(data[bounds], sea[bounds]), extent=extent, vmin=0, vmax=1,
                           interpolation='nearest', cmap=blend)
        m = lo & (data.reshape(384, 3, 384, 3).mean((1, 3)) >= .5)
        here = m.repeat(3, 0).repeat(3, 1)[bounds]
        if here.any():
            y, x = np.nonzero(here)
            ax.scatter(extent[0]+(x+.5)*.02, extent[3]-(y+.5)*.02, marker='s',
                       s=1.9, c='white', linewidths=0)
        cax = ax.inset_axes([.05, -.079, .90, .022])
        cb = fig.colorbar(artist, cax=cax, orientation='horizontal')
        cb.set_ticks([0., .5, 1.], labels=['0%', '50%', '100%'])
        cb.ax.tick_params(length=0, labelsize=8, pad=1)
        cb.outline.set_visible(False)
    a = case['with_wind']
    fig.text(.045, .045, 'White pixels mark majority-grass cells measured at 60 m on gentle ground.  '
             'This window maximizes gentle area independently of cover.  All four maps share a colour scale.',
             fontsize=10.4, color=note)
    fig.text(.045, .022, f"Across the island, the joint case has {a['equivalent60_km2']:.3f} km² grass equivalent "
             f"and a {a['grass60']['largest_km2']:.4f} km² largest majority patch.  These are uncalibrated "
             'habitat estimates.', fontsize=10.4, color=note)
    fig.savefig(folder / f'{seed}-E2.png', dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    folder = p.parse_args().out
    os.environ['MPLCONFIGDIR'] = str(folder / 'matplotlib')
    os.environ['MPLBACKEND'] = 'Agg'
    for seed in (281115, 321492):
        compare(folder, seed)
