"""Render diagnostic maps directly from E1 fields. Never alter simulation data."""
from pathlib import Path
import os
import argparse
import json

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import numpy as np
from scipy.ndimage import uniform_filter


def window(eligible):
    """Maximize gentle area in a window, independently of either treatment."""
    n = 201
    count = np.rint(uniform_filter(eligible.astype(float), n, mode='constant') * n**2)
    r, c = np.unravel_index(count.argmax(), count.shape)
    r = int(np.clip(r, n//2, len(count)-1-n//2))
    c = int(np.clip(c, n//2, len(count)-1-n//2))
    return slice(r-100, r+101), slice(c-100, c+101)


def compare(folder, seed):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    from matplotlib.patches import Patch, Rectangle

    with np.load(folder / f'{seed}-cover.npz', allow_pickle=False) as data:
        payload = dict(data)
    stats = json.loads((folder / f'{seed}-E1.json').read_text())
    x = stats['experiments']['central']
    control = stats['experiments']['g13']
    title = '#183136'
    muted = '#3f5654'
    ocean = '#183748'
    water = payload['sea'] | (payload['standing'] >= .05)
    row, col = window(payload['eligible'])
    r, c = row.start, col.start
    extent = (-11.52 + c*.02, -11.52 + col.stop*.02,
              11.52 - row.stop*.02, 11.52-r*.02)
    all_extent = (-11.52, 11.52, -11.52, 11.52)
    grass = LinearSegmentedColormap.from_list(
        'grasses', ['#565949', '#939673', '#c1c189', '#eff196', '#fffbb7'])
    grass.set_bad(ocean)
    wind = plt.get_cmap('magma').copy()
    wind.set_bad(ocean)
    wet = plt.get_cmap('BrBG_r').copy()
    wet.set_bad(ocean)
    legend = {'forest': '#184f39', 'shrub': '#739057', 'grass': '#ece27f',
              'wet': '#529ca2', 'bare': '#b0a68f'}

    def mixture(bounds):
        from matplotlib.colors import to_rgb
        rgb = sum(payload[k][bounds][..., None] * np.array(to_rgb(value))
                  for k, value in legend.items())
        rgb[water[bounds]] = to_rgb(ocean)
        return np.clip(rgb, 0, 1)

    fig = plt.figure(figsize=(15.5, 12.2), facecolor='#f8f7f2')
    fig.text(.046, .95, 'Storm exposure and woody succession', color=title,
             weight='bold', fontsize=22)
    fig.text(.046, .919, f'Icefall   /   {seed}     •     E1 experiment on G13 terrain     •     '
             'Potential fractional cover     •     North up, axes in km', fontsize=12, color=muted)
    axes = fig.subplots(2, 3)
    fig.subplots_adjust(left=.046, right=.98, bottom=.128, top=.867, hspace=.24, wspace=.11)
    for index, ax in enumerate(axes.ravel()):
        ax.set_frame_on(False)
        ax.tick_params(axis='both', length=0, pad=4, labelsize=8, colors=muted)
        if index < 3:
            ax.set_xticks([-10, -5, 0, 5, 10])
            ax.set_yticks([-10, -5, 0, 5, 10])
            ax.add_patch(Rectangle((extent[0], extent[2]), 4.02, 4.02,
                                   edgecolor='#ff684a', lw=1.15, fill=False))
        for tick in ax.get_xticklabels()+ax.get_yticklabels():
            tick.set_fontfamily('DejaVu Sans')
    for ax, name in zip(axes[0], ['g13', 'grass', 'tree']):
        is_wind = name == 'tree'
        im = ax.imshow(np.ma.masked_array(payload[name], water), extent=all_extent,
                       cmap=wind if is_wind else grass,
                       interpolation='nearest', **({'norm': LogNorm(.0001, .3, clip=True)}
                                                    if is_wind else dict(vmin=0, vmax=1)))
        if is_wind:
            w_im = im
        else:
            g_im = im
    close = row, col
    ax = axes[1, 0]
    wet_im = ax.imshow(np.ma.masked_array(payload['water_table'][close], water[close]),
                       cmap=wet, vmin=0, vmax=.84, interpolation='nearest', extent=extent)
    axes[1, 1].imshow(mixture(close), interpolation='nearest', extent=extent)
    ax = axes[1, 2]
    # Extend the full-coverage 60 m classification to the 20 m plotting
    # grid with nearest-neighbour replication, never threshold smooth colors.
    in60 = payload['eligible60']
    gr60 = payload['grass'].reshape(384, 3, 384, 3).mean((1, 3))
    value = (in60.astype(int) + (in60 & (gr60 >= .5)).astype(int)).repeat(3, 0).repeat(3, 1)[close]
    from matplotlib.colors import ListedColormap
    ax.imshow(value, vmin=0, vmax=2, extent=extent, interpolation='nearest',
              cmap=ListedColormap(['#556168', '#c8cebe', '#fbc128']))
    for ax, label in zip(axes.ravel(), [
            f"G13 grass   ·   {control['equivalent60_km2']:.2f} km² equivalent",
            f"E1 grass   ·   {x['equivalent60_km2']:.2f} km² equivalent",
            'Tree storm hazard   ·   per year',
            'Water table depth   ·   m',
            'E1 cover   ·   mixed by fraction',
            'Majority grass   ·   60 m cells']):
        ax.set_title(label, loc='left', fontsize=12, color=title, pad=9, weight='bold')
    for ax, artist, ticks, labels in [
            (axes[0, 0], g_im, [0, .5, 1.], ['0%', '50%', '100%']),
            (axes[0, 1], g_im, [0, .5, 1.], ['0%', '50%', '100%']),
            (axes[0, 2], w_im, [.0001, .001, .01, .1], ['≤0.0001', '0.001', '0.01', '0.1']),
            (axes[1, 0], wet_im, [0, .14, .42, .84], ['0.0', '0.14', '0.42', '≥0.84'])]:
        color_ax = ax.inset_axes([.06, -.082, .88, .022])
        cb = fig.colorbar(artist, cax=color_ax, orientation='horizontal')
        cb.set_ticks(ticks, labels=labels)
        cb.outline.set_visible(False)
        cb.ax.tick_params(labelsize=8, pad=2, length=0, colors=title, which='both')
    for ax, parts in [(axes[1, 1], legend), (axes[1, 2], {
            'excluded': '#556168', 'gentle': '#c8cebe', '≥50%': '#fbc128'})]:
        ax.legend(handles=[Patch(facecolor=color, label=key) for key, color in parts.items()],
                  loc='upper center', bbox_to_anchor=(.5, -.045), ncol=len(parts),
                  handlelength=1.1, handletextpad=.35, columnspacing=.8,
                  fontsize=8, frameon=False, labelcolor=title)
    fig.text(.046, .044, 'Orange frame marks the 4.02 km square with the most gentle lowland.  '
             'Water is blue.  Full maps show all elevations, while totals count only eligible 60 m cells.',
             fontsize=10.4, color=muted)
    fig.text(.046, .021, f"Across this island’s eligible ground, {x['grass60']['km2']:.4f} km² "
             f"has majority grass in E1.  The largest patch is {x['grass60']['largest_km2']:.4f} km².  "
             'Wind mortality remains uncalibrated.', fontsize=10.4, color=muted)
    fig.savefig(folder / f'{seed}-E1.png', dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('runs/g14-eco'))
    folder = p.parse_args().out
    os.environ['MPLCONFIGDIR'] = str(folder / 'matplotlib')
    os.environ['MPLBACKEND'] = 'Agg'
    for seed in (281115, 321492):
        compare(folder, seed)
